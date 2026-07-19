import os

from django.conf import settings
from django.urls import reverse
from django.utils import timezone

from .models import WorkshopSmsLog
from .sms_providers import send_platform_kavenegar, send_via_provider, uses_own_sms_panel

QUOTA_EXEMPT_SUBJECTS = frozenset({'mh_appointment_owner'})

SMS_TEMPLATES = {
    'app_promo': {
        'title': 'دعوت به اپ مکانیک همراه',
        'subject': 'mh_app_promo',
        'body': (
            'سلام {name}،\n'
            'کارگاه {workshop_name} شما را به اپ «مکانیک همراه» دعوت می‌کند.\n'
            'ثبت خودرو، یادآور سرویس و دریافت اعلان از کارگاه ما.\n'
            'ثبت‌نام: {app_url}'
        ),
    },
    'oil_reminder': {
        'title': 'یادآور تعویض روغن',
        'subject': 'mh_manual',
        'body': (
            'سلام {name}،\n'
            'زمان سرویس خودروی {plate} در کارگاه {workshop_name} فرا رسیده است.\n'
            'برای رزرو نوبت با ما تماس بگیرید.'
        ),
    },
    'car_ready': {
        'title': 'آماده شدن خودرو',
        'subject': 'mh_manual',
        'body': (
            'سلام {name}،\n'
            'خودروی شما در کارگاه {workshop_name} آماده تحویل است.\n'
            'لطفاً در ساعات کاری مراجعه فرمایید.'
        ),
    },
    'birthday': {
        'title': 'تبریک تولد',
        'subject': 'mh_manual',
        'body': (
            'تولدتان مبارک {name} عزیز!\n'
            'کارگاه {workshop_name} منتظر دیدار شماست.'
        ),
    },
    'custom': {
        'title': 'متن دلخواه',
        'subject': 'mh_manual',
        'body': '{message}',
    },
}


def monthly_sms_limit(workshop=None):
    if workshop:
        from .models import WorkshopSmsSubscription
        subscription = getattr(workshop, 'sms_subscription', None)
        if subscription and subscription.is_active():
            return subscription.monthly_sms_limit
    return getattr(settings, 'WORKSHOP_MONTHLY_SMS_QUOTA', 30)


def get_sms_plans():
    return getattr(settings, 'WORKSHOP_SMS_PLANS', [])


def get_sms_plan(plan_id):
    for plan in get_sms_plans():
        if plan['id'] == plan_id:
            return plan
    return None


def get_workshop_subscription(workshop):
    return getattr(workshop, 'sms_subscription', None)


def has_active_sms_subscription(workshop):
    subscription = get_workshop_subscription(workshop)
    return bool(subscription and subscription.is_active())


def request_sms_subscription(workshop, plan_id):
    from .models import WorkshopSmsSubscription

    plan = get_sms_plan(plan_id)
    if not plan:
        return None, 'پلن انتخاب‌شده معتبر نیست.'

    subscription, created = WorkshopSmsSubscription.objects.get_or_create(
        workshop=workshop,
        defaults={
            'plan_id': plan['id'],
            'status': WorkshopSmsSubscription.STATUS_PENDING,
            'monthly_sms_limit': plan['monthly_limit'],
            'monthly_price': plan['monthly_price'],
        },
    )
    if not created:
        if subscription.is_active():
            return subscription, 'اشتراک شما فعال است.'
        subscription.plan_id = plan['id']
        subscription.monthly_sms_limit = plan['monthly_limit']
        subscription.monthly_price = plan['monthly_price']
        subscription.status = WorkshopSmsSubscription.STATUS_PENDING
        subscription.save()
    return subscription, ''


def serialize_subscription(subscription):
    if not subscription:
        return None
    plan = get_sms_plan(subscription.plan_id) or {}
    return {
        'plan_id': subscription.plan_id,
        'plan_name': plan.get('name', subscription.plan_id),
        'status': subscription.status,
        'status_label': subscription.get_status_display(),
        'is_active': subscription.is_active(),
        'monthly_sms_limit': subscription.monthly_sms_limit,
        'monthly_price': subscription.monthly_price,
        'paid_until': subscription.paid_until.isoformat() if subscription.paid_until else None,
        'activated_at': subscription.activated_at.isoformat() if subscription.activated_at else None,
        'requested_at': subscription.requested_at.isoformat() if subscription.requested_at else None,
    }


def _month_start():
    return timezone.localdate().replace(day=1)


def count_quota_usage(workshop):
    if uses_own_sms_panel(workshop):
        return 0
    return WorkshopSmsLog.objects.filter(
        workshop=workshop,
        created_at__date__gte=_month_start(),
        is_sent=True,
    ).exclude(
        subject__in=QUOTA_EXEMPT_SUBJECTS,
    ).count()


def get_sms_platform_health():
    """Public health flags for workshop SMS (no secrets exposed)."""
    api_key = os.getenv('KAVENEGAR_API_KEY', '') or getattr(settings, 'KAVENEGAR_API_KEY', '')
    ready = bool((api_key or '').strip())
    return {
        'platform_sms_ready': ready,
        'message': (
            'ارسال پیامک پلتفرم آماده است.'
            if ready else
            'Kavenegar تنظیم نشده — دعوت و یادآور تا پیکربندی API ارسال نمی‌شود.'
        ),
    }


def get_sms_quota_status(workshop):
    if uses_own_sms_panel(workshop):
        return {
            'monthly_limit': 0,
            'used': 0,
            'remaining': 0,
            'month_start': _month_start().isoformat(),
            'uses_own_panel': True,
            'provider_label': workshop.sms_config.get_provider_display(),
            'tier': 'own_panel',
            'subscription': None,
        }
    subscription = get_workshop_subscription(workshop)
    subscription_data = serialize_subscription(subscription)
    active_subscription = has_active_sms_subscription(workshop)
    limit = monthly_sms_limit(workshop)
    used = count_quota_usage(workshop)
    if active_subscription:
        tier = 'subscription'
        provider_label = 'اشتراک پیامک مکانیک همراه'
    else:
        tier = 'free'
        provider_label = 'پیامک رایگان مکانیک همراه'
    return {
        'monthly_limit': limit,
        'used': used,
        'remaining': max(0, limit - used),
        'month_start': _month_start().isoformat(),
        'uses_own_panel': False,
        'provider_label': provider_label,
        'tier': tier,
        'subscription': subscription_data,
        'subscription_active': active_subscription,
    }


def has_sms_quota(workshop, count=1):
    if uses_own_sms_panel(workshop):
        return True
    return count_quota_usage(workshop) + count <= monthly_sms_limit(workshop)


def get_customer_app_url(workshop=None, request=None, next_path=None):
    from urllib.parse import urlencode

    path = reverse('mh_auth:customer-register')
    if request:
        base = request.build_absolute_uri(path)
    else:
        base = path

    query = {}
    if workshop:
        query['ref'] = f'w{workshop.pk}'
        if next_path is None:
            from workshop.services import ensure_workshop_public_slug
            ensure_workshop_public_slug(workshop)
            if workshop.public_slug:
                next_path = reverse('workshop_public', kwargs={'slug': workshop.public_slug})
    if next_path:
        query['next'] = next_path
    if not query:
        return base
    separator = '&' if '?' in base else '?'
    return f'{base}{separator}{urlencode(query)}'


def render_sms_template(template_key, workshop, customer=None, vehicle=None, custom_message='', request=None):
    template = SMS_TEMPLATES.get(template_key, SMS_TEMPLATES['custom'])
    name = customer.full_name if customer else 'مشتری'
    plate = vehicle.plate if vehicle else (customer.vehicles.first().plate if customer else '—')
    context = {
        'name': name,
        'workshop_name': workshop.name,
        'plate': plate,
        'app_url': get_customer_app_url(workshop, request=request),
        'message': custom_message.strip(),
    }
    return template['body'].format(**context), template['subject']


def dispatch_sms_send(workshop, phone, message):
    if uses_own_sms_panel(workshop):
        return send_via_provider(workshop.sms_config, phone, message)
    api_key = os.getenv('KAVENEGAR_API_KEY', '') or getattr(settings, 'KAVENEGAR_API_KEY', '')
    return send_platform_kavenegar(api_key, phone, message)


def send_workshop_sms(workshop, phone, message, subject='mh_reminder', reminder=None, appointment=None):
    counts_toward_quota = subject not in QUOTA_EXEMPT_SUBJECTS and not uses_own_sms_panel(workshop)

    if counts_toward_quota and not has_sms_quota(workshop):
        log = WorkshopSmsLog.objects.create(
            workshop=workshop,
            phone=phone,
            subject=subject,
            message=message,
            is_sent=False,
            reminder=reminder,
            appointment=appointment,
        )
        return False, log, 'سهمیه پیامک این ماه تمام شده است. اشتراک پیامک را تمدید کنید.'

    log = WorkshopSmsLog.objects.create(
        workshop=workshop,
        phone=phone,
        subject=subject,
        message=message,
        is_sent=False,
        reminder=reminder,
        appointment=appointment,
    )

    if not phone:
        return False, log, 'شماره موبایل وارد نشده است.'

    if not uses_own_sms_panel(workshop):
        api_key = os.getenv('KAVENEGAR_API_KEY', '') or getattr(settings, 'KAVENEGAR_API_KEY', '')
        if not api_key:
            return False, log, 'ارسال پیامک پیکربندی نشده است.'

    sent, error = dispatch_sms_send(workshop, phone, message)
    log.is_sent = sent
    log.save(update_fields=['is_sent'])
    if not sent:
        return False, log, error or 'ارسال پیامک ناموفق بود.'
    return True, log, ''


def send_sms_campaign(workshop, customers, template_key, custom_message='', request=None):
    if not customers:
        return {'sent': 0, 'failed': 0, 'skipped': 0, 'errors': ['مشتری انتخاب نشده است.']}

    if not uses_own_sms_panel(workshop):
        remaining = get_sms_quota_status(workshop)['remaining']
        if remaining <= 0:
            return {
                'sent': 0, 'failed': 0, 'skipped': len(customers),
                'errors': ['سهمیه پیامک تمام شده است. از منوی «اشتراک پیامک» پلن مناسب را انتخاب کنید.'],
            }

    sent = 0
    failed = 0
    skipped = 0
    errors = []

    for index, customer in enumerate(customers):
        if not has_sms_quota(workshop):
            skipped += len(customers) - index
            errors.append('سهمیه پیامک در حین ارسال تمام شد.')
            break

        if not customer.phone:
            skipped += 1
            continue

        vehicle = customer.vehicles.first()
        message, subject = render_sms_template(
            template_key, workshop, customer=customer, vehicle=vehicle,
            custom_message=custom_message, request=request,
        )
        ok, _log, error = send_workshop_sms(workshop, customer.phone, message, subject=subject)
        if ok:
            sent += 1
        else:
            failed += 1
            if error and error not in errors:
                errors.append(error)

    return {
        'sent': sent,
        'failed': failed,
        'skipped': skipped,
        'errors': errors,
        'quota': get_sms_quota_status(workshop),
    }


def send_test_sms(workshop, phone):
    if not uses_own_sms_panel(workshop):
        return False, 'ابتدا پنل پیامک را فعال و ذخیره کنید.'
    message = f'تست اتصال پنل پیامک — {workshop.name}\nمکانیک همراه'
    sent, error = send_via_provider(workshop.sms_config, phone, message)
    return sent, error or 'پیامک تست ارسال شد.'


def get_sms_templates_for_ui():
    return [
        {'key': key, 'title': value['title'], 'preview': value['body']}
        for key, value in SMS_TEMPLATES.items()
        if key != 'custom'
    ]


def serialize_sms_config(config):
    if not config:
        return None
    return {
        'provider': config.provider,
        'provider_label': config.get_provider_display(),
        'sender_line': config.sender_line,
        'username': config.username,
        'is_enabled': config.is_enabled,
        'has_credentials': config.has_credentials(),
        'masked_api_key': config.masked_api_key(),
        'uses_own_panel': config.is_enabled and config.has_credentials(),
    }


def build_reminder_message(reminder, vehicle=None):
    workshop_name = reminder.workshop.name
    parts = [f'همراه مکانیک — یادآور سرویس {workshop_name}']
    parts.append(reminder.title)
    if reminder.due_date:
        parts.append(f'سررسید: {reminder.due_date}')
    if reminder.due_km:
        parts.append(f'کیلومتر: {reminder.due_km:,}')
    if vehicle:
        parts.append(f'خودرو: {vehicle.plate}')
    return '\n'.join(parts)


def build_appointment_message(appointment, event='created'):
    labels = {
        'created': 'درخواست نوبت ثبت شد',
        'confirmed': 'نوبت شما تأیید شد',
        'rejected': 'نوبت شما رد شد',
        'cancelled': 'نوبت لغو شد',
    }
    title = labels.get(event, 'به‌روزرسانی نوبت')
    return (
        f'همراه مکانیک — {title}\n'
        f'کارگاه: {appointment.workshop.name}\n'
        f'خدمت: {appointment.get_service_type_display()}\n'
        f'تاریخ: {appointment.preferred_date}'
        + (f'\nساعت: {appointment.preferred_time}' if appointment.preferred_time else '')
    )
