import logging
import re

from django.db.models import Q

from . import torob_api
from . import torob_sync
from .part_catalog_data import DEFAULT_PART_CATALOG

logger = logging.getLogger(__name__)


def _normalize_query(value):
    text = (value or '').strip()
    text = re.sub(r'\s+', ' ', text)
    return text


def ensure_part_catalog():
    from .models import PartCatalog

    for row in DEFAULT_PART_CATALOG:
        fields = {k: v for k, v in row.items() if k != 'quotes'}
        if not fields.get('torob_search_query'):
            fields['torob_search_query'] = fields.get('name', '')
        PartCatalog.objects.update_or_create(
            slug=fields['slug'],
            defaults=fields,
        )


def _serialize_quote(quote):
    return {
        'store_key': quote.store_key,
        'store_name': quote.store_name,
        'product_title': quote.product_title,
        'price': quote.price,
        'product_url': quote.product_url,
        'source': quote.source,
        'last_synced_at': quote.last_synced_at.isoformat() if quote.last_synced_at else None,
    }


def _serialize_quote_dict(row):
    return {
        'store_key': row['store_key'],
        'store_name': row['store_name'],
        'product_title': row.get('product_title', ''),
        'price': row['price'],
        'product_url': row['product_url'],
        'source': row.get('source', 'torob'),
        'last_synced_at': None,
    }


def _attach_totals(data, quotes, labor_min=0, labor_max=0):
    prices = [q['price'] for q in quotes if q.get('price')]
    data['labor_price_min'] = labor_min
    data['labor_price_max'] = labor_max
    data['quotes'] = quotes
    data['quote_count'] = len(quotes)
    data['price_min'] = min(prices) if prices else None
    data['price_max'] = max(prices) if prices else None
    if prices:
        data['total_min'] = min(prices) + labor_min
        data['total_max'] = max(prices) + labor_max
        data['total_avg'] = (data['total_min'] + data['total_max']) // 2
    else:
        data['total_min'] = labor_min
        data['total_max'] = labor_max
        data['total_avg'] = (labor_min + labor_max) // 2
    return data


def _active_quotes_qs(part):
    return part.quotes.filter(is_active=True, source='torob').order_by('price')


def _serialize_part(part, include_quotes=True, sync_if_stale=True):
    if sync_if_stale and torob_sync._is_stale(part):
        try:
            torob_sync.sync_part_from_torob(part)
            part.refresh_from_db()
        except Exception as exc:
            logger.warning('Torob sync skipped for %s: %s', part.slug, exc)

    quotes_qs = _active_quotes_qs(part)
    quotes = [_serialize_quote(q) for q in quotes_qs] if include_quotes else []
    has_torob_quotes = quotes_qs.exists()
    data = {
        'id': part.id,
        'slug': part.slug,
        'name': part.name,
        'category': part.category,
        'category_label': part.get_category_display(),
        'vehicle_models': part.vehicle_models,
        'is_popular': part.is_popular,
        'torob_live': has_torob_quotes and not part.torob_sync_error,
        'torob_sync_error': part.torob_sync_error,
        'last_torob_sync_at': part.last_torob_sync_at.isoformat() if part.last_torob_sync_at else None,
        'torob_product_url': part.torob_product_url,
    }
    return _attach_totals(data, quotes, part.labor_price_min, part.labor_price_max)


def _find_catalog_match(name):
    from .models import PartCatalog

    normalized = _normalize_query(name)
    if not normalized:
        return None
    return PartCatalog.objects.filter(is_active=True, name__icontains=normalized[:80]).first()


def _serialize_torob_item(item, labor_min=0, labor_max=0):
    catalog_match = _find_catalog_match(item.get('name', ''))
    if catalog_match:
        labor_min = catalog_match.labor_price_min
        labor_max = catalog_match.labor_price_max

    slug = f"torob-{item['prk']}" if item.get('prk') else f"torob-search-{abs(hash(item.get('name', '')))}"
    quotes = [{
        'store_key': 'torob',
        'store_name': 'ترب',
        'product_title': item.get('name') or '',
        'price': item['price'],
        'product_url': item.get('web_url') or 'https://torob.com/',
        'source': 'torob',
        'last_synced_at': None,
    }]
    data = {
        'id': None,
        'slug': slug,
        'name': item.get('name') or '',
        'category': catalog_match.category if catalog_match else 'other',
        'category_label': catalog_match.get_category_display() if catalog_match else 'ترب',
        'vehicle_models': catalog_match.vehicle_models if catalog_match else item.get('shop_text', ''),
        'is_popular': False,
        'torob_live': True,
        'torob_sync_error': '',
        'last_torob_sync_at': None,
        'torob_product_url': item.get('web_url') or '',
        'torob_prk': item.get('prk') or '',
        'torob_search_id': str(item.get('search_id') or ''),
    }
    return _attach_totals(data, quotes, labor_min, labor_max)


def _search_local_catalog(query, limit=12):
    from .models import PartCatalog

    tokens = [t for t in query.lower().split(' ') if len(t) >= 2]
    qs = PartCatalog.objects.filter(is_active=True).prefetch_related('quotes')
    filters = Q(name__icontains=query)
    filters |= Q(keywords__icontains=query)
    filters |= Q(vehicle_models__icontains=query)
    filters |= Q(torob_search_query__icontains=query)
    for token in tokens:
        filters |= Q(name__icontains=token)
        filters |= Q(keywords__icontains=token)

    candidates = list(qs.filter(filters).distinct()[:50])
    query_lower = query.lower()

    def rank(part):
        name_lower = part.name.lower()
        score = 0
        if name_lower == query_lower:
            score += 100
        elif query_lower in name_lower:
            score += 60
        if part.is_popular:
            score += 5
        return score

    ranked = sorted(candidates, key=lambda part: (rank(part), part.name), reverse=True)
    return [_serialize_part(part) for part in ranked[:limit]]


def search_parts(query, limit=12):
    ensure_part_catalog()
    normalized = _normalize_query(query)
    if not normalized:
        return get_popular_parts(limit=limit), None

    try:
        live_items = torob_api.search_products(normalized, limit=limit)
        if live_items:
            return [_serialize_torob_item(item) for item in live_items], 'torob'
    except torob_api.TorobCaptchaError as exc:
        logger.warning('Torob captcha for search %s: %s', normalized, exc)
        local = _search_local_catalog(normalized, limit=limit)
        if local:
            return local, 'catalog_stale'
        return [], 'torob_captcha'
    except torob_api.TorobAPIError as exc:
        logger.warning('Torob search fallback for %s: %s', normalized, exc)

    local = _search_local_catalog(normalized, limit=limit)
    return local, 'catalog' if local else None


def get_live_torob_part(prk, search_id):
    offers = torob_api.get_offers_for_product(prk, search_id)
    if not offers:
        raise torob_api.TorobAPIError('No offers returned from Torob')

    details = torob_api.get_product_details(prk, search_id)
    name = (details.get('name1') or details.get('name2') or offers[0].get('product_title') or '').strip()
    catalog_match = _find_catalog_match(name)
    labor_min = catalog_match.labor_price_min if catalog_match else 0
    labor_max = catalog_match.labor_price_max if catalog_match else 0

    data = {
        'id': None,
        'slug': f'torob-{prk}',
        'name': name,
        'category': catalog_match.category if catalog_match else 'other',
        'category_label': catalog_match.get_category_display() if catalog_match else 'ترب',
        'vehicle_models': catalog_match.vehicle_models if catalog_match else '',
        'is_popular': False,
        'torob_live': True,
        'torob_sync_error': '',
        'last_torob_sync_at': None,
        'torob_product_url': details.get('web_client_absolute_url') or offers[0]['product_url'],
        'torob_prk': prk,
        'torob_search_id': str(search_id),
    }
    quotes = [_serialize_quote_dict(row) for row in offers]
    return _attach_totals(data, quotes, labor_min, labor_max)


def get_part_by_slug(slug, search_id=None):
    ensure_part_catalog()
    if slug.startswith('torob-') and search_id:
        prk = slug.replace('torob-', '', 1)
        try:
            return get_live_torob_part(prk, search_id)
        except torob_api.TorobAPIError:
            return None

    from .models import PartCatalog

    part = PartCatalog.objects.filter(is_active=True, slug=slug).prefetch_related('quotes').first()
    if not part:
        return None
    return _serialize_part(part)


def get_popular_parts(limit=8):
    from .models import PartCatalog

    ensure_part_catalog()
    parts = list(PartCatalog.objects.filter(is_active=True, is_popular=True).prefetch_related('quotes')[:limit])
    results = []
    for part in parts:
        if torob_sync._is_stale(part):
            try:
                torob_sync.sync_part_from_torob(part)
                part.refresh_from_db()
            except Exception as exc:
                logger.warning('Popular part sync failed for %s: %s', part.slug, exc)
        results.append(_serialize_part(part, sync_if_stale=False))
    return results
