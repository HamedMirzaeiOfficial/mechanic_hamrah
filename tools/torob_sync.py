import logging
from datetime import timedelta

from django.db import transaction
from django.utils import timezone

from . import torob_api

logger = logging.getLogger(__name__)


def _part_search_query(part):
    return (part.torob_search_query or part.name or '').strip()


def _is_stale(part):
    from django.conf import settings
    ttl_seconds = int(getattr(settings, 'TOROB_PART_SYNC_TTL', 21600))
    if not part.last_torob_sync_at:
        return True
    return part.last_torob_sync_at < timezone.now() - timedelta(seconds=ttl_seconds)


def sync_part_from_torob(part, force=False):
    from .models import PartCatalog, PartStoreQuote

    if not force and not _is_stale(part):
        return part, False

    query = _part_search_query(part)
    error = ''
    offers = []

    try:
        search_results = torob_api.search_products(query, limit=3)
        if not search_results:
            error = 'نتیجه‌ای در ترب یافت نشد'
        else:
            best = search_results[0]
            part.torob_prk = best.get('prk') or ''
            part.torob_search_id = str(best.get('search_id') or '')
            if best.get('name'):
                part.torob_product_name = best['name'][:300]
            if best.get('web_url'):
                part.torob_product_url = best['web_url'][:500]
            if part.torob_prk and part.torob_search_id:
                offers = torob_api.get_offers_for_product(part.torob_prk, part.torob_search_id)
            elif best.get('price'):
                offers = [{
                    'store_key': 'torob',
                    'store_name': 'ترب',
                    'product_title': best.get('name') or part.name,
                    'price': best['price'],
                    'product_url': best.get('web_url') or 'https://torob.com/',
                    'source': 'torob',
                }]
            if not offers:
                error = 'قیمت فروشگاه از ترب دریافت نشد'
    except torob_api.TorobCaptchaError as exc:
        error = 'دریافت قیمت از ترب موقتاً مسدود شده است'
        logger.warning('Torob captcha for part %s: %s', part.slug, exc)
    except torob_api.TorobAPIError as exc:
        error = str(exc)
        logger.warning('Torob API error for part %s: %s', part.slug, exc)

    part.torob_sync_error = error[:500] if error else ''
    if offers:
        part.last_torob_sync_at = timezone.now()
        _replace_part_quotes(part, offers)
    else:
        part.save(update_fields=[
            'torob_prk', 'torob_search_id', 'torob_product_name', 'torob_product_url',
            'torob_sync_error', 'last_torob_sync_at', 'updated_at',
        ])
    return PartCatalog.objects.filter(pk=part.pk).prefetch_related('quotes').first(), bool(offers)


@transaction.atomic
def _replace_part_quotes(part, offers):
    from .models import PartStoreQuote

    part.quotes.filter(source='torob').delete()
    PartStoreQuote.objects.bulk_create([
        PartStoreQuote(
            part=part,
            store_key=row['store_key'][:80],
            store_name=row['store_name'][:120],
            product_title=row.get('product_title', '')[:300],
            price=row['price'],
            product_url=row['product_url'][:500],
            source='torob',
            is_active=True,
        )
        for row in offers
    ])
    part.last_torob_sync_at = timezone.now()
    part.save(update_fields=[
        'torob_prk', 'torob_search_id', 'torob_product_name', 'torob_product_url',
        'torob_sync_error', 'last_torob_sync_at', 'updated_at',
    ])


def sync_all_parts(force=False, limit=None):
    from .models import PartCatalog

    qs = PartCatalog.objects.filter(is_active=True).order_by('id')
    if limit:
        qs = qs[:limit]
    synced = 0
    failed = 0
    for part in qs:
        _, ok = sync_part_from_torob(part, force=force)
        if ok:
            synced += 1
        else:
            failed += 1
    return {'synced': synced, 'failed': failed, 'total': synced + failed}
