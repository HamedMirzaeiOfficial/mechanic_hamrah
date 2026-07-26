import hashlib
import logging
import re
import time
from urllib.parse import parse_qs, urlparse

import requests
from django.conf import settings
from django.core.cache import cache

logger = logging.getLogger(__name__)

_SESSION = None


class TorobAPIError(Exception):
    pass


class TorobCaptchaError(TorobAPIError):
    pass


def _settings(name, default):
    return getattr(settings, name, default)


def _base_url():
    return _settings('TOROB_API_BASE', 'https://api.torob.com/v4/').rstrip('/') + '/'


def _headers():
    custom = _settings('TOROB_EXTRA_HEADERS', None)
    if isinstance(custom, dict) and custom:
        return dict(custom)

    return {
        'User-Agent': _settings(
            'TOROB_USER_AGENT',
            'Mozilla/5.0 (Linux; Android 13; Pixel 7) AppleWebKit/537.36 '
            '(KHTML, like Gecko) Chrome/122.0.0.0 Mobile Safari/537.36',
        ),
        'Accept': 'application/json, text/plain, */*',
        'Accept-Language': 'fa-IR,fa;q=0.9,en-US;q=0.8,en;q=0.7',
        'Referer': 'https://torob.com/',
        'Origin': 'https://torob.com',
        'X-Requested-With': 'XMLHttpRequest',
    }


def _proxies():
    proxy = _settings('TOROB_PROXY', '') or ''
    if not proxy:
        return None
    return {'http': proxy, 'https': proxy}


def _session():
    global _SESSION
    if _SESSION is None:
        _SESSION = requests.Session()
        _SESSION.headers.update(_headers())
    return _SESSION


def _warmup_session():
    if _cache_get('torob:session_warmed'):
        return
    try:
        _session().get(
            'https://torob.com/',
            timeout=int(_settings('TOROB_API_TIMEOUT', 12)),
            proxies=_proxies(),
        )
        _cache_set('torob:session_warmed', True, 3600)
    except requests.RequestException:
        pass


def _cache_get(key):
    try:
        return cache.get(key)
    except Exception:
        return None


def _cache_set(key, value, timeout):
    try:
        cache.set(key, value, timeout=timeout)
    except Exception:
        pass


def _rate_limit_wait():
    min_interval = float(_settings('TOROB_MIN_REQUEST_INTERVAL', 1.5))
    key = 'torob:last_request_ts'
    last = _cache_get(key)
    if last is not None:
        elapsed = time.time() - float(last)
        if elapsed < min_interval:
            time.sleep(min_interval - elapsed)
    _cache_set(key, time.time(), 60)


def _cache_key(prefix, *parts):
    raw = ':'.join(str(p) for p in parts)
    digest = hashlib.sha256(raw.encode('utf-8')).hexdigest()[:24]
    return f'torob:{prefix}:{digest}'


def _stale_cache_key(prefix, *parts):
    return _cache_key(f'stale:{prefix}', *parts)


def _extract_url_param(url, param):
    if not url:
        return ''
    parsed = urlparse(url)
    values = parse_qs(parsed.query).get(param)
    if values:
        return values[0]
    token = f'{param}='
    idx = url.find(token)
    if idx == -1:
        return ''
    start = idx + len(token)
    end = url.find('&', start)
    return url[start:end if end != -1 else None]


def _parse_price(value):
    if value is None:
        return None
    if isinstance(value, (int, float)):
        num = int(value)
        return num if num > 0 else None
    digits = re.sub(r'[^\d]', '', str(value))
    if not digits:
        return None
    num = int(digits)
    return num if num > 0 else None


def _is_captcha_response(response):
    if response.status_code == 490:
        return True
    text = response.text or ''
    return 'آیا شما یک ربات هستید' in text or 'arcaptcha' in text.lower()


def _captcha_cooldown_seconds():
    return int(_settings('TOROB_CAPTCHA_COOLDOWN', 300))


def _is_captcha_cooldown():
    return bool(_cache_get('torob:captcha_blocked'))


def _set_captcha_cooldown():
    _cache_set('torob:captcha_blocked', True, _captcha_cooldown_seconds())


def _request_json(path, params, cache_prefix, cache_ttl):
    cache_key = _cache_key(cache_prefix, path, params)
    stale_key = _stale_cache_key(cache_prefix, path, params)

    cached = _cache_get(cache_key)
    if cached is not None:
        return cached

    if _is_captcha_cooldown():
        stale = _cache_get(stale_key)
        if stale is not None:
            return stale
        raise TorobCaptchaError('Torob captcha blocked the request')

    _warmup_session()
    _rate_limit_wait()
    url = _base_url() + path.lstrip('/')
    timeout = int(_settings('TOROB_API_TIMEOUT', 12))

    try:
        response = _session().get(
            url,
            params=params,
            headers=_headers(),
            timeout=timeout,
            proxies=_proxies(),
        )
    except requests.RequestException as exc:
        stale = _cache_get(stale_key)
        if stale is not None:
            logger.warning('Torob connection failed, using stale cache: %s', exc)
            return stale
        raise TorobAPIError(f'Torob connection failed: {exc}') from exc

    if _is_captcha_response(response):
        _set_captcha_cooldown()
        stale = _cache_get(stale_key)
        if stale is not None:
            logger.warning('Torob captcha blocked, using stale cache for %s', path)
            return stale
        raise TorobCaptchaError('Torob captcha blocked the request')

    if not response.ok:
        stale = _cache_get(stale_key)
        if stale is not None:
            logger.warning('Torob HTTP %s, using stale cache', response.status_code)
            return stale
        raise TorobAPIError(f'Torob HTTP {response.status_code}')

    try:
        data = response.json()
    except ValueError as exc:
        raise TorobAPIError('Torob returned invalid JSON') from exc

    ttl = int(cache_ttl)
    _cache_set(cache_key, data, ttl)
    stale_ttl = int(_settings('TOROB_STALE_CACHE_TTL', 604800))
    _cache_set(stale_key, data, stale_ttl)
    return data


def _normalize_search_item(item):
    prk = item.get('prk') or item.get('random_key') or _extract_url_param(item.get('more_info_url'), 'prk')
    search_id = item.get('search_id') or _extract_url_param(item.get('more_info_url'), 'search_id')
    price = _parse_price(item.get('price') or item.get('price_text'))
    name = (item.get('name1') or item.get('name2') or '').strip()
    web_url = item.get('web_client_absolute_url') or item.get('more_info_url') or ''
    if web_url and not web_url.startswith('http'):
        web_url = 'https://torob.com' + web_url
    return {
        'prk': prk,
        'search_id': search_id,
        'name': name,
        'price': price,
        'shop_text': item.get('shop_text') or '',
        'web_url': web_url,
        'image_url': item.get('image_url') or '',
        'raw': item,
    }


def search_products(query, page=0, limit=12):
    query = (query or '').strip()
    if not query:
        return []

    ttl = int(_settings('TOROB_CACHE_TTL_SEARCH', 1800))
    data = _request_json(
        'base-product/search/',
        {'q': query, 'page': page},
        'search',
        ttl,
    )
    results = []
    for item in data.get('results') or []:
        normalized = _normalize_search_item(item)
        if normalized['name'] and normalized['price']:
            results.append(normalized)
        if len(results) >= limit:
            break
    return results


def get_product_details(prk, search_id):
    if not prk or search_id in (None, ''):
        raise TorobAPIError('Missing Torob product identifiers')

    ttl = int(_settings('TOROB_CACHE_TTL_DETAILS', 3600))
    return _request_json(
        'base-product/details/',
        {'prk': prk, 'search_id': search_id},
        'details',
        ttl,
    )


def _shop_slug(shop_name, page_url=''):
    combined = f'{shop_name or ""} {page_url or ""}'.lower()
    if 'digikala' in combined or 'دیجی' in (shop_name or ''):
        return 'digikala', 'دیجی‌کالا'
    if 'snappshop' in combined or 'اسنپ' in (shop_name or ''):
        return 'snappshop', 'اسنپ‌مارکت'
    if 'basalam' in combined or 'باسلام' in (shop_name or ''):
        return 'basalam', 'باسلام'
    if 'torob' in combined or shop_name in ('ترب',):
        return 'torob', 'ترب'

    slug = re.sub(r'[^\w\-]+', '-', (shop_name or 'shop').strip(), flags=re.UNICODE)
    slug = re.sub(r'-+', '-', slug).strip('-').lower()[:60] or 'shop'
    display = (shop_name or 'فروشگاه').strip()[:120]
    return slug, display


def extract_shop_offers(details, max_offers=None):
    max_offers = max_offers or int(_settings('TOROB_SYNC_MAX_OFFERS', 8))
    products_info = details.get('products_info') if isinstance(details, dict) else {}
    offers = products_info.get('result') if isinstance(products_info, dict) else []
    if not isinstance(offers, list):
        offers = []

    parsed = []
    for offer in offers:
        price = _parse_price(offer.get('price') or offer.get('price_text'))
        if not price:
            continue
        page_url = offer.get('page_url') or offer.get('web_client_absolute_url') or offer.get('url') or ''
        if page_url and not str(page_url).startswith('http'):
            page_url = 'https://torob.com' + page_url
        shop_name = offer.get('shop_name') or offer.get('shop') or offer.get('shop_text') or ''
        store_key, store_label = _shop_slug(shop_name, page_url)
        title = (offer.get('name1') or offer.get('name') or offer.get('product_name') or shop_name or '').strip()
        parsed.append({
            'store_key': store_key,
            'store_name': store_label if store_label != store_key else (shop_name or store_label),
            'product_title': title,
            'price': price,
            'product_url': page_url or 'https://torob.com/',
            'source': 'torob',
        })

    parsed.sort(key=lambda row: row['price'])
    deduped = []
    seen = set()
    for row in parsed:
        if row['store_key'] in seen:
            continue
        seen.add(row['store_key'])
        deduped.append(row)
        if len(deduped) >= max_offers:
            break
    return deduped


def get_offers_for_product(prk, search_id, max_offers=None):
    details = get_product_details(prk, search_id)
    offers = extract_shop_offers(details, max_offers=max_offers)
    if offers:
        return offers

    name = (details.get('name1') or details.get('name2') or '').strip()
    price = _parse_price(details.get('price') or details.get('price_text'))
    web_url = details.get('web_client_absolute_url') or details.get('page_url') or 'https://torob.com/'
    if price:
        return [{
            'store_key': 'torob',
            'store_name': 'ترب',
            'product_title': name,
            'price': price,
            'product_url': web_url,
            'source': 'torob',
        }]
    return []
