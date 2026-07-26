"""Customer-facing AI helpers: symptoms, service book, OBD/warning guide.

Works offline with rule-based matching. Optional OpenAI-compatible LLM
enhancement via MH_AI_* settings when configured.
"""

from __future__ import annotations

import json
import logging
import re
import urllib.error
import urllib.request
from typing import Any

from django.conf import settings
from django.core.cache import cache
from django.urls import reverse

from . import services as tool_services

logger = logging.getLogger(__name__)

AI_DISCLAIMER = (
    'این راهنما جایگزین معاینه حضوری نیست. در صورت صدای غیرعادی، بوی سوختگی، '
    'افت قدرت شدید یا چراغ قرمز داشبورد، خودرو را متوقف کنید و به مکانیک مراجعه کنید.'
)

URGENCY_LABELS = {
    'high': 'فوری — همین امروز',
    'medium': 'مهم — در چند روز آینده',
    'low': 'غیر فوری — در سرویس بعدی',
}

# Keyword rules: (keywords, id, title, urgency, summary, tool_slugs)
SYMPTOM_RULES = [
    (
        ('تق تق', 'تق‌تق', 'جیغ ترمز', 'صدا ترمز', 'لنت', 'ترمز'),
        'brakes',
        'سیستم ترمز / لنت',
        'high',
        'صدای غیرعادی موقع ترمز معمولاً به لنت، دیسک یا رطوبت مربوط است. اگر پدال نرم یا مسیر کج شد، فوراً توقف کنید.',
        ('price-estimate', 'find-workshop'),
    ),
    (
        ('چراغ چک', 'چک انجین', 'check engine', 'چراغ موتور', 'دیاگ', 'obd'),
        'check_engine',
        'چراغ چک انجین',
        'medium',
        'چراغ چک یعنی واحد کنترل موتور خطایی ثبت کرده. بدون لرزش شدید معمولاً می‌توانید برانید، ولی کد خطا را با دیاگ بخوانید.',
        ('obd-codes', 'find-workshop'),
    ),
    (
        ('روغن', 'چراغ روغن', 'فشار روغن', 'نشتی روغن'),
        'oil',
        'روغن موتور',
        'high',
        'چراغ روغن یا صدای خشک موتور نشانه کمبود فشار است. موتور را خاموش کنید و سطح روغن را چک کنید؛ رانندگی ادامه ندهید.',
        ('oil-interval', 'oil-viscosity', 'warning-lights'),
    ),
    (
        ('داغ', 'جوش', 'رادیاتور', 'دمای آب', 'بخار', 'ضدیخ'),
        'overheat',
        'دمای موتور / خنک‌کاری',
        'high',
        'داغ شدن موتور می‌تواند واشر سرسیلندر یا پمپ آب را خراب کند. متوقف شوید، کاپوت را باز کنید و بعد از خنک شدن مایع را چک کنید.',
        ('warning-lights', 'find-workshop'),
    ),
    (
        ('باتری', 'استارت نمی', 'استارت نمی‌', 'دینام', 'چراغ باتری'),
        'battery',
        'باتری / شارژ',
        'medium',
        'ضعف استارت یا چراغ باتری معمولاً به باتری، دینام یا اتصالات مربوط است. ولتاژ را تست کنید و ترمینال‌ها را تمیز کنید.',
        ('battery-guide', 'find-workshop'),
    ),
    (
        ('تایر', 'لاستیک', 'فشار باد', 'پنچر', 'لرزش فرمان'),
        'tire',
        'تایر و فشار باد',
        'low',
        'فشار نامناسب یا بالانس ضعیف باعث لرزش و مصرف بیشتر می‌شود. فشار را با استاندارد خودرو تنظیم کنید.',
        ('tire-pressure',),
    ),
    (
        ('سوخت', 'بنزین', 'مصرف زیاد', 'بوی بنزین'),
        'fuel',
        'سوخت و احتراق',
        'medium',
        'مصرف غیرعادی یا بوی بنزین می‌تواند نشتی، سنسور اکسیژن یا فیلتر هوا باشد. بوی شدید را جدی بگیرید.',
        ('fuel-consumption', 'obd-codes'),
    ),
    (
        ('کولر', 'تهویه', 'باد گرم', 'گاز کولر'),
        'ac',
        'سیستم کولر',
        'low',
        'باد گرم معمولاً کمبود گاز، کمپرسور یا فیلتر کابین است. غیر فوری است مگر بوی سوختگی از موتور.',
        ('maintenance-checklist', 'find-workshop'),
    ),
    (
        ('گیربکس', 'دنده', 'اتومات', 'تقه دنده'),
        'transmission',
        'گیربکس',
        'high',
        'تقه یا لغزش دنده را جدی بگیرید؛ ادامه رانندگی می‌تواند آسیب گران‌قیمت بدهد. دیاگ گیربکس توصیه می‌شود.',
        ('obd-codes', 'find-workshop'),
    ),
    (
        ('لرزش', 'می‌لرزد', 'می لرزد', 'جاکوب', ' misfire', 'شمع'),
        'misfire',
        'لرزش موتور / احتراق',
        'medium',
        'لرزش درجا اغلب شمع، کویل یا انژکتور است. اگر چراغ چک هم روشن است، کد OBD را بخوانید.',
        ('obd-codes', 'price-estimate'),
    ),
]

OBD_PLAIN = {
    'P0300': {
        'severity': 'medium',
        'plain': 'موتور گاهی درست نمی‌سوزاند (مisfire تصادفی). معمولاً شمع، کویل یا سوخت است.',
        'go_mechanic': 'اگر لرزش شدید یا چراغ چشمک‌زن است، همین امروز به مکانیک بروید.',
    },
    'P0420': {
        'severity': 'low',
        'plain': 'کاتالیزور اگزوز بازده پایینی نشان می‌دهد. اغلب هنوز قابل رانندگی است.',
        'go_mechanic': 'در سرویس بعدی دیاگ و بررسی سنسور اکسیژن کافی است مگر بوی تخم‌مرغ یا افت قدرت.',
    },
    'P0171': {
        'severity': 'medium',
        'plain': 'مخلوط هوا/سوخت رقیق است؛ ممکن است نشتی هوا یا سنسور MAF باشد.',
        'go_mechanic': 'اگر مصرف بالا یا لرزش دارید، زودتر بررسی کنید.',
    },
    'P0442': {
        'severity': 'low',
        'plain': 'نشتی کوچک در سیستم بخار بنزین (معمولاً در باک یا شیلنگ Evap).',
        'go_mechanic': 'غیر فوری؛ در سرویس دوره‌ای قابل رفع است.',
    },
    'P0128': {
        'severity': 'low',
        'plain': 'موتور دیر به دمای کاری می‌رسد؛ اغلب ترموستات گیر کرده.',
        'go_mechanic': 'غیر فوری ولی در زمستان بخاری ضعیف می‌شود — تعویض ترموستات رایج است.',
    },
    'P0500': {
        'severity': 'medium',
        'plain': 'سیگنال سرعت خودرو مشکل دارد؛ ممکن است کیلومترشمار یا ABS تحت تأثیر باشد.',
        'go_mechanic': 'اگر ABS یا پایداری فعال شد، زودتر بروید.',
    },
    'P0700': {
        'severity': 'high',
        'plain': 'واحد کنترل گیربکس خطایی ثبت کرده؛ جزئیات در کدهای گیربکس است.',
        'go_mechanic': 'بله — دیاگ تخصصی گیربکس توصیه می‌شود، مخصوصاً با تقه یا لغزش.',
    },
    'C0035': {
        'severity': 'medium',
        'plain': 'سنسور سرعت چرخ ABS مشکل دارد؛ ترمز معمولی معمولاً کار می‌کند.',
        'go_mechanic': 'ABS ممکن است غیرفعال باشد؛ در باران/برف احتیاط کنید و سنسور را چک کنید.',
    },
}

WARNING_PLAIN = {
    'oil': {
        'plain': 'چراغ روغن یعنی فشار روغن کم است. ادامه رانندگی می‌تواند موتور را نابود کند.',
        'go_mechanic': 'فوراً توقف کنید؛ اگر سطح روغن کم نیست، بکسل به تعمیرگاه.',
    },
    'engine': {
        'plain': 'چراغ چک انجین خطای الکترونیکی موتور را نشان می‌دهد؛ شدت از کم تا زیاد متغیر است.',
        'go_mechanic': 'با لرزش/دود فوری بروید؛ بدون علامت می‌توانید تا دیاگ نزدیک برانید.',
    },
    'battery': {
        'plain': 'سیستم شارژ یا باتری مشکل دارد؛ ممکن است وسط راه خاموش شوید.',
        'go_mechanic': 'اگر چراغ روشن ماند، دینام و باتری را زود چک کنید.',
    },
    'brake': {
        'plain': 'هشدار ترمز یا ABS — سطح روغن ترمز یا سنسور چرخ را جدی بگیرید.',
        'go_mechanic': 'بله، قبل از سفرهای طولانی حتماً بررسی شود.',
    },
    'temp': {
        'plain': 'دمای آب بالاست؛ خطر جوش آوردن و آسیب سرسیلندر.',
        'go_mechanic': 'فوراً توقف و خنک کردن؛ بعد از خنک شدن به مکانیک.',
    },
    'tire': {
        'plain': 'فشار باد حداقل یک تایر خارج از محدوده است.',
        'go_mechanic': 'غیر فوری؛ فشار را تنظیم کنید. اگر پنچری مکرر است، مراجعه کنید.',
    },
}


def get_ai_config():
    return {
        'api_key': getattr(settings, 'MH_AI_API_KEY', '') or '',
        'base_url': (getattr(settings, 'MH_AI_BASE_URL', '') or 'https://api.openai.com/v1').rstrip('/'),
        'model': getattr(settings, 'MH_AI_MODEL', '') or 'gpt-4o-mini',
        'enabled': bool(getattr(settings, 'MH_AI_API_KEY', '')),
        'rate_limit': int(getattr(settings, 'MH_AI_RATE_LIMIT_PER_HOUR', 30) or 30),
    }


def check_rate_limit(user_key: str) -> tuple[bool, str]:
    cfg = get_ai_config()
    limit = max(1, cfg['rate_limit'])
    cache_key = f'mh_ai_rl:{user_key}'
    count = cache.get(cache_key, 0)
    if count >= limit:
        return False, 'تعداد درخواست‌ها زیاد است. کمی بعد دوباره تلاش کنید.'
    cache.set(cache_key, count + 1, timeout=3600)
    return True, ''


def _normalize(text: str) -> str:
    text = (text or '').strip().lower()
    replacements = {
        'ي': 'ی',
        'ك': 'ک',
        '‌': ' ',
        '\u200c': ' ',
    }
    for src, dst in replacements.items():
        text = text.replace(src, dst)
    return re.sub(r'\s+', ' ', text)


def _tool_links(slugs: tuple[str, ...] | list[str]) -> list[dict[str, str]]:
    from .catalog import TOOLS

    by_slug = {t['slug']: t for t in TOOLS}
    links = []
    for slug in slugs:
        tool = by_slug.get(slug)
        if not tool:
            continue
        try:
            url = reverse(tool['url_name'])
        except Exception:
            continue
        links.append({
            'slug': slug,
            'title': tool['title'],
            'url': url,
            'description': tool.get('description', ''),
        })
    return links


def resolve_booking_cta(user=None, request=None) -> dict[str, str]:
    """Prefer invited/linked workshop book URL; else find-workshop."""
    find_url = reverse('tools:find-workshop')
    cta = {
        'label': 'پیدا کردن کارگاه',
        'url': find_url,
        'reason': 'کارگاه تأییدشده نزدیک خود را پیدا کنید.',
    }
    workshop = None
    try:
        from workshop.models import Workshop, WorkshopCustomer
        from workshop.services import (
            ensure_workshop_public_slug,
            parse_workshop_invite_ref,
        )

        if user and getattr(user, 'is_authenticated', False):
            phone = (getattr(user, 'phone', None) or '').strip()
            if not phone:
                from accounts.models import CustomerProfile
                profile = CustomerProfile.objects.filter(user=user).first()
                phone = (getattr(profile, 'phone', None) or '') if profile else ''
            if phone:
                link = (
                    WorkshopCustomer.objects
                    .filter(phone=phone, is_active=True)
                    .select_related('workshop')
                    .order_by('-created_at')
                    .first()
                )
                if link:
                    workshop = link.workshop

        if request is not None and not workshop:
            from accounts.mh_invite import MH_INVITE_REF_SESSION
            ref = request.session.get(MH_INVITE_REF_SESSION)
            workshop_id = parse_workshop_invite_ref(ref)
            if workshop_id:
                workshop = Workshop.objects.filter(pk=workshop_id).first()

        if workshop:
            ensure_workshop_public_slug(workshop)
            book_path = reverse('workshop_public_book', kwargs={'slug': workshop.public_slug})
            cta = {
                'label': f'رزرو نوبت از {workshop.name}',
                'url': book_path,
                'reason': 'کارگاه شما در مکانیک همراه ثبت است.',
                'workshop_name': workshop.name,
            }
    except Exception:
        logger.exception('resolve_booking_cta failed')
    return cta


def analyze_symptoms(
    symptom_text: str,
    *,
    brand: str = '',
    model: str = '',
    year: str = '',
    user=None,
    request=None,
) -> dict[str, Any]:
    text = _normalize(symptom_text)
    matches = []
    for keywords, rule_id, title, urgency, summary, tool_slugs in SYMPTOM_RULES:
        score = sum(1 for kw in keywords if kw in text)
        if score:
            matches.append({
                'id': rule_id,
                'title': title,
                'urgency': urgency,
                'urgency_label': URGENCY_LABELS.get(urgency, urgency),
                'summary': summary,
                'score': score,
                'related_tools': _tool_links(tool_slugs),
            })
    matches.sort(key=lambda m: (
        {'high': 0, 'medium': 1, 'low': 2}.get(m['urgency'], 9),
        -m['score'],
    ))

    if not matches:
        matches = [{
            'id': 'general',
            'title': 'نیاز به بررسی عمومی',
            'urgency': 'medium',
            'urgency_label': URGENCY_LABELS['medium'],
            'summary': (
                'علائم را دقیق‌تر بنویسید یا به مکانیک مراجعه کنید. '
                'می‌توانید از چراغ‌های هشدار و کدهای OBD هم کمک بگیرید.'
            ),
            'score': 0,
            'related_tools': _tool_links(('warning-lights', 'obd-codes', 'find-workshop')),
        }]

    vehicle_bits = ' '.join(p for p in (brand, model, year) if p).strip()
    headline = matches[0]['title']
    if vehicle_bits:
        headline = f'{headline} — {vehicle_bits}'

    result = {
        'headline': headline,
        'possibilities': matches[:4],
        'top_urgency': matches[0]['urgency'],
        'top_urgency_label': matches[0]['urgency_label'],
        'booking': resolve_booking_cta(user=user, request=request),
        'disclaimer': AI_DISCLAIMER,
        'source': 'rules',
        'llm_note': '',
    }

    llm_note = _maybe_llm_symptom_note(symptom_text, matches[:3], vehicle_bits)
    if llm_note:
        result['llm_note'] = llm_note
        result['source'] = 'rules+llm'

    return result


def _maybe_llm_symptom_note(symptom_text, matches, vehicle_bits) -> str:
    cfg = get_ai_config()
    if not cfg['enabled']:
        return ''
    context = [
        {'title': m['title'], 'urgency': m['urgency'], 'summary': m['summary']}
        for m in matches
    ]
    prompt = (
        'تو مشاور خودرو برای راننده ایرانی هستی. کوتاه و فارسی ساده جواب بده. '
        'تشخیص قطعی نده. حداکثر ۳ جمله. بر اساس احتمالات داده‌شده یک جمع‌بندی بده.\n'
        f'علائم: {symptom_text}\n'
        f'خودرو: {vehicle_bits or "نامشخص"}\n'
        f'احتمالات: {json.dumps(context, ensure_ascii=False)}'
    )
    return _call_chat_completion(prompt) or ''


def explain_service_book(entries: list[dict], *, user=None, request=None) -> dict[str, Any]:
    vehicle_summaries = []
    for entry in entries or []:
        vehicle = entry.get('vehicle') or {}
        name = f"{vehicle.get('brand', '')} {vehicle.get('model', '')}".strip() or 'خودرو'
        plate = vehicle.get('plate') or ''
        if not entry.get('has_records'):
            vehicle_summaries.append({
                'vehicle_label': f'{name} ({plate})'.strip(),
                'status': 'empty',
                'bullets': [
                    'هنوز سرویسی از کارگاه همکار ثبت نشده است.',
                    'با لینک دعوت کارگاه یا ثبت پلاک، سوابق اینجا می‌آید.',
                ],
                'next_actions': [
                    'پلاک را در بخش خودروهای من کامل کنید.',
                    'یادآور شخصی برای روغن یا لنت بسازید.',
                ],
            })
            continue

        bullets = []
        next_actions = []
        soonest_plan = None
        for workshop in entry.get('workshops') or []:
            inv_count = len(workshop.get('invoices') or [])
            if inv_count:
                last = workshop['invoices'][0]
                amount = last.get('total') or last.get('total_amount') or '—'
                date = last.get('created_at_jalali') or '—'
                bullets.append(
                    f"در «{workshop.get('workshop_name')}» حدود {inv_count} فاکتور ثبت شده؛ "
                    f"آخرین: {date} ({amount} تومان)."
                )
            for plan in workshop.get('service_plans') or []:
                title = plan.get('title') or plan.get('display_title') or 'سرویس'
                due_date = plan.get('next_due_date')
                due_km = plan.get('next_due_km')
                why = _service_why(title)
                line = f'«{title}»'
                if due_km:
                    line += f' تا حدود {due_km} کیلومتر'
                if due_date:
                    line += f' / سررسید {due_date}'
                line += f' — {why}'
                bullets.append(line)
                if due_km or due_date:
                    candidate = {'title': title, 'due_km': due_km, 'due_date': due_date}
                    if soonest_plan is None:
                        soonest_plan = candidate
            if workshop.get('workshop_id'):
                next_actions.append(
                    f"در صورت نیاز از کارگاه «{workshop.get('workshop_name')}» نوبت بگیرید."
                )

        if soonest_plan:
            next_actions.insert(
                0,
                f"نزدیک‌ترین مورد: {soonest_plan['title']} را عقب نیندازید؛ "
                f"عقب افتادن سرویس دوره‌ای استهلاک را بالا می‌برد.",
            )
        next_actions.append('می‌توانید یادآور شخصی در ابزار یادآور سرویس بسازید.')

        vehicle_summaries.append({
            'vehicle_label': f'{name} ({plate})'.strip(),
            'status': 'has_records',
            'bullets': bullets[:8] or ['سوابق جزئی ثبت شده است.'],
            'next_actions': next_actions[:4],
        })

    if not vehicle_summaries:
        vehicle_summaries = [{
            'vehicle_label': 'بدون خودرو',
            'status': 'empty',
            'bullets': ['ابتدا یک خودرو با پلاک ثبت کنید.'],
            'next_actions': ['رفتن به خودروهای من'],
        }]

    result = {
        'title': 'خلاصه دفترچه سرویس به زبان ساده',
        'vehicles': vehicle_summaries,
        'booking': resolve_booking_cta(user=user, request=request),
        'reminder_url': reverse('tools:service-reminder'),
        'disclaimer': AI_DISCLAIMER,
        'source': 'rules',
        'llm_note': '',
    }
    llm_note = _maybe_llm_service_book_note(vehicle_summaries)
    if llm_note:
        result['llm_note'] = llm_note
        result['source'] = 'rules+llm'
    return result


def _service_why(title: str) -> str:
    t = _normalize(title)
    if 'روغن' in t:
        return 'روغن کهنه روانکاری را کم می‌کند و سایش موتور را زیاد می‌کند.'
    if 'لنت' in t or 'ترمز' in t:
        return 'لنت نازک مسافت توقف را طولانی و خطرناک می‌کند.'
    if 'فیلتر' in t:
        return 'فیلتر کثیف جریان هوا/روغن را مختل و مصرف را بالا می‌برد.'
    if 'شمع' in t:
        return 'شمع ضعیف باعث لرزش، استارت سخت و مصرف بیشتر می‌شود.'
    if 'تسمه' in t:
        return 'پارگی تسمه می‌تواند آسیب سنگین موتور بدهد.'
    return 'سرویس به‌موقع از خرابی ناگهانی و هزینه بیشتر جلوگیری می‌کند.'


def _maybe_llm_service_book_note(summaries) -> str:
    cfg = get_ai_config()
    if not cfg['enabled']:
        return ''
    prompt = (
        'برای راننده ایرانی به فارسی ساده و کوتاه (حداکثر ۴ جمله) دفترچه سرویس را جمع‌بندی کن. '
        'تشخیص پزشکی/مکانیکی قطعی نده.\n'
        f'داده: {json.dumps(summaries, ensure_ascii=False)[:3500]}'
    )
    return _call_chat_completion(prompt) or ''


def explain_obd_or_warning(query: str, *, include_llm: bool = True) -> dict[str, Any]:
    q = _normalize(query)
    code_match = re.search(r'\b([pcbu][0-9]{4})\b', q, re.I)
    hits = []

    codes = tool_services.get_obd_codes()
    lights = tool_services.get_warning_lights()

    if code_match:
        code = code_match.group(1).upper()
        for item in codes:
            if item['code'].upper() == code:
                hits.append(_build_obd_hit(item, score=10))
                break

    for item in codes:
        blob = _normalize(f"{item['code']} {item['title']} {item['action']}")
        score = _token_overlap(q, blob)
        if item['code'].lower() in q:
            score += 5
        if score > 0:
            hits.append(_build_obd_hit(item, score=score))

    for item in lights:
        blob = _normalize(f"{item['title']} {item['action']} {item.get('icon', '')}")
        score = _token_overlap(q, blob)
        for kw in ('چراغ', 'هشدار', 'داشبورد', item['title'], item.get('icon', '')):
            if kw and _normalize(kw) in q:
                score += 2
        if score > 0:
            hits.append(_build_warning_hit(item, score=score))

    # de-dupe by key
    seen = set()
    unique = []
    for hit in sorted(hits, key=lambda h: -h['score']):
        key = (hit['kind'], hit['key'])
        if key in seen:
            continue
        seen.add(key)
        unique.append(hit)

    if not unique:
        unique = [{
            'kind': 'general',
            'key': 'unknown',
            'title': 'مورد دقیقی پیدا نشد',
            'severity': 'medium',
            'severity_label': URGENCY_LABELS['medium'],
            'plain': (
                'کد OBD (مثل P0300) یا نام چراغ (روغن، چک انجین، ترمز) را بنویسید '
                'تا توضیح ساده‌تر بدهیم.'
            ),
            'action': 'از فهرست کدهای OBD یا چراغ‌های هشدار هم می‌توانید جستجو کنید.',
            'go_mechanic': 'اگر مطمئن نیستید، یک دیاگ ساده در کارگاه کافی است.',
            'score': 0,
            'related_tools': _tool_links(('obd-codes', 'warning-lights', 'find-workshop')),
        }]

    top = unique[:5]
    result = {
        'query': query,
        'matches': top,
        'best': top[0],
        'booking_url': reverse('tools:find-workshop'),
        'disclaimer': AI_DISCLAIMER,
        'source': 'catalog-rag',
        'llm_note': '',
    }
    if include_llm:
        llm_note = _maybe_llm_guide_note(query, top[:3])
        if llm_note:
            result['llm_note'] = llm_note
            result['source'] = 'catalog-rag+llm'
    return result


def stream_llm_guide_note(query: str, matches) -> str:
    return _maybe_llm_guide_note(query, matches)


def _build_obd_hit(item: dict, score: int) -> dict:
    extra = OBD_PLAIN.get(item['code'].upper(), {})
    severity = extra.get('severity', 'medium')
    return {
        'kind': 'obd',
        'key': item['code'],
        'title': f"{item['code']} — {item['title']}",
        'severity': severity,
        'severity_label': URGENCY_LABELS.get(severity, severity),
        'plain': extra.get('plain') or f"معنی رایج: {item['title']}.",
        'action': item['action'],
        'go_mechanic': extra.get('go_mechanic') or 'در صورت لرزش یا افت قدرت به مکانیک مراجعه کنید.',
        'score': score,
        'related_tools': _tool_links(('obd-codes', 'find-workshop')),
    }


def _build_warning_hit(item: dict, score: int) -> dict:
    extra = WARNING_PLAIN.get(item.get('icon'), {})
    severity = item.get('severity', 'medium')
    return {
        'kind': 'warning',
        'key': item.get('icon') or item['title'],
        'title': item['title'],
        'severity': severity,
        'severity_label': URGENCY_LABELS.get(severity, severity),
        'plain': extra.get('plain') or item['action'],
        'action': item['action'],
        'go_mechanic': extra.get('go_mechanic') or 'بر اساس شدت چراغ اقدام کنید.',
        'score': score,
        'related_tools': _tool_links(('warning-lights', 'find-workshop')),
    }


def _token_overlap(query: str, blob: str) -> int:
    q_tokens = [t for t in query.split() if len(t) > 1]
    if not q_tokens:
        return 0
    return sum(1 for t in q_tokens if t in blob)


def _maybe_llm_guide_note(query: str, matches) -> str:
    cfg = get_ai_config()
    if not cfg['enabled']:
        return ''
    compact = [
        {'title': m['title'], 'plain': m['plain'], 'go_mechanic': m['go_mechanic']}
        for m in matches
    ]
    prompt = (
        'برای راننده ایرانی به فارسی ساده توضیح بده (حداکثر ۳ جمله). '
        'فقط بر اساس داده؛ تشخیص قطعی نده.\n'
        f'سؤال: {query}\n'
        f'نتایج: {json.dumps(compact, ensure_ascii=False)}'
    )
    return _call_chat_completion(prompt) or ''


def _call_chat_completion(user_prompt: str) -> str | None:
    cfg = get_ai_config()
    if not cfg['enabled']:
        return None
    payload = {
        'model': cfg['model'],
        'messages': [
            {
                'role': 'system',
                'content': (
                    'You are a cautious Persian-language car advisor for Mechanic Hamrah. '
                    'Never claim certainty. Always stay practical and short.'
                ),
            },
            {'role': 'user', 'content': user_prompt},
        ],
        'temperature': 0.3,
        'max_tokens': 280,
    }
    data = json.dumps(payload).encode('utf-8')
    req = urllib.request.Request(
        f"{cfg['base_url']}/chat/completions",
        data=data,
        headers={
            'Content-Type': 'application/json',
            'Authorization': f"Bearer {cfg['api_key']}",
        },
        method='POST',
    )
    try:
        with urllib.request.urlopen(req, timeout=12) as resp:
            body = json.loads(resp.read().decode('utf-8'))
        content = body['choices'][0]['message']['content'].strip()
        return content
    except (urllib.error.URLError, urllib.error.HTTPError, KeyError, IndexError, TimeoutError, json.JSONDecodeError) as exc:
        logger.warning('MH AI LLM call failed: %s', exc)
        return None


def log_ai_event(event: str, *, user=None, metadata=None):
    try:
        from workshop.services import log_funnel_event
        log_funnel_event(event, user=user, metadata=metadata or {})
    except Exception:
        logger.exception('log_ai_event failed')
