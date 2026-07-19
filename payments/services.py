import json
import logging
import urllib.error
import urllib.request
from datetime import timedelta

from django.conf import settings
from django.urls import reverse
from django.utils import timezone

from .models import Payment

logger = logging.getLogger(__name__)


def _merchant_id():
    return (getattr(settings, 'ZARINPAL_MERCHANT_ID', '') or '').strip()


def _use_sandbox():
    return bool(getattr(settings, 'ZARINPAL_SANDBOX', True))


def _api_base():
    if _use_sandbox():
        return 'https://sandbox.zarinpal.com/pg/v4/payment'
    return 'https://payment.zarinpal.com/pg/v4/payment'


def _start_pay_url(authority):
    if _use_sandbox():
        return f'https://sandbox.zarinpal.com/pg/StartPay/{authority}'
    return f'https://www.zarinpal.com/pg/StartPay/{authority}'


def _post_json(url, payload):
    data = json.dumps(payload).encode('utf-8')
    req = urllib.request.Request(
        url,
        data=data,
        headers={'Content-Type': 'application/json', 'Accept': 'application/json'},
        method='POST',
    )
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            body = resp.read().decode('utf-8')
            return json.loads(body)
    except urllib.error.HTTPError as exc:
        body = exc.read().decode('utf-8', errors='ignore')
        logger.warning('ZarinPal HTTP error %s: %s', exc.code, body)
        try:
            return json.loads(body)
        except json.JSONDecodeError:
            return {'errors': {'message': f'HTTP {exc.code}'}}
    except Exception as exc:
        logger.exception('ZarinPal request failed')
        return {'errors': {'message': str(exc)}}


def is_zarinpal_configured():
    return bool(_merchant_id())


def get_payment_ops_health():
    merchant = is_zarinpal_configured()
    return {
        'gateway': 'zarinpal' if merchant else 'mock',
        'gateway_ready': merchant,
        'sandbox': _use_sandbox() if merchant else False,
        'message': (
            'درگاه زرین‌پال فعال است.'
            if merchant else
            'درگاه آزمایشی (mock) فعال است — برای تولید ZARINPAL_MERCHANT_ID را تنظیم کنید.'
        ),
    }


def create_payment(*, user, purpose, object_id, amount, description, metadata=None):
    return Payment.objects.create(
        user=user,
        purpose=purpose,
        object_id=object_id,
        amount=int(amount),
        description=description[:255],
        metadata=metadata or {},
    )


def request_gateway_redirect(request, payment):
    """
    Start payment. Returns (redirect_url, error_message).
    When merchant id is missing, uses local mock gateway.
    """
    callback = request.build_absolute_uri(reverse('payments:callback'))
    merchant = _merchant_id()

    if not merchant:
        payment.authority = f'MOCK-{payment.pk}'
        payment.status = Payment.STATUS_REDIRECTED
        payment.gateway = 'mock'
        payment.save(update_fields=['authority', 'status', 'gateway', 'updated_at'])
        mock_url = reverse('payments:mock-pay', kwargs={'pk': payment.pk})
        return request.build_absolute_uri(mock_url), None

    payload = {
        'merchant_id': merchant,
        'amount': payment.amount * 10,
        'callback_url': callback,
        'description': payment.description,
        'metadata': {
            'payment_id': payment.pk,
            'purpose': payment.purpose,
            'mobile': getattr(payment.user, 'phone', '') or '',
        },
    }
    result = _post_json(f'{_api_base()}/request.json', payload)
    data = (result or {}).get('data') or {}
    authority = data.get('authority')
    code = data.get('code')
    if not authority or code not in (100, '100'):
        errors = (result or {}).get('errors') or {}
        message = errors.get('message') or data.get('message') or 'خطا در اتصال به درگاه پرداخت'
        payment.status = Payment.STATUS_FAILED
        payment.metadata = {**(payment.metadata or {}), 'gateway_error': result}
        payment.save(update_fields=['status', 'metadata', 'updated_at'])
        return None, message

    payment.authority = authority
    payment.status = Payment.STATUS_REDIRECTED
    payment.gateway = 'zarinpal'
    payment.save(update_fields=['authority', 'status', 'gateway', 'updated_at'])
    return _start_pay_url(authority), None


def verify_payment(payment, authority=None):
    """
    Verify payment with gateway. Returns (ok: bool, message: str).
    """
    if payment.status == Payment.STATUS_PAID:
        return True, 'قبلاً پرداخت شده است.'

    authority = authority or payment.authority
    if not authority:
        return False, 'شناسه پرداخت نامعتبر است.'

    if payment.gateway == 'mock' or str(authority).startswith('MOCK-'):
        payment.status = Payment.STATUS_PAID
        payment.ref_id = f'MOCKREF-{payment.pk}'
        payment.paid_at = timezone.now()
        payment.save(update_fields=['status', 'ref_id', 'paid_at', 'updated_at'])
        apply_payment_success(payment)
        return True, success_message_for(payment)

    merchant = _merchant_id()
    if not merchant:
        return False, 'پیکربندی درگاه ناقص است.'

    result = _post_json(f'{_api_base()}/verify.json', {
        'merchant_id': merchant,
        'amount': payment.amount * 10,
        'authority': authority,
    })
    data = (result or {}).get('data') or {}
    code = data.get('code')
    if code in (100, 101, '100', '101'):
        payment.status = Payment.STATUS_PAID
        payment.ref_id = str(data.get('ref_id') or '')
        payment.paid_at = timezone.now()
        payment.metadata = {**(payment.metadata or {}), 'verify': data}
        payment.save(update_fields=['status', 'ref_id', 'paid_at', 'metadata', 'updated_at'])
        apply_payment_success(payment)
        return True, success_message_for(payment)

    payment.status = Payment.STATUS_FAILED
    payment.metadata = {**(payment.metadata or {}), 'verify_error': result}
    payment.save(update_fields=['status', 'metadata', 'updated_at'])
    errors = (result or {}).get('errors') or {}
    return False, errors.get('message') or 'پرداخت تأیید نشد.'


def apply_payment_success(payment):
    if payment.purpose == Payment.PURPOSE_GPS:
        from tracking.models import GpsOrder
        order = GpsOrder.objects.filter(pk=payment.object_id).first()
        if order and order.status == GpsOrder.STATUS_PENDING:
            order.status = GpsOrder.STATUS_CONFIRMED
            order.save(update_fields=['status', 'updated_at'])
        return

    if payment.purpose == Payment.PURPOSE_SMS:
        from workshop.models import WorkshopSmsSubscription
        from workshop.sms_services import get_sms_plan

        subscription = WorkshopSmsSubscription.objects.filter(pk=payment.object_id).first()
        if not subscription:
            return
        plan = get_sms_plan(subscription.plan_id) or {}
        subscription.status = WorkshopSmsSubscription.STATUS_ACTIVE
        subscription.activated_at = timezone.now()
        subscription.paid_until = timezone.localdate() + timedelta(days=30)
        subscription.monthly_sms_limit = plan.get('monthly_limit', subscription.monthly_sms_limit)
        subscription.monthly_price = plan.get('monthly_price', subscription.monthly_price)
        subscription.payment_note = f'online:{payment.ref_id or payment.authority}'
        subscription.save()
        return

    if payment.purpose == Payment.PURPOSE_FEATURED:
        from workshop.models import Workshop
        from workshop.services import upgrade_to_featured

        workshop = Workshop.objects.filter(pk=payment.object_id).first()
        if workshop:
            upgrade_to_featured(workshop)
        return

    if payment.purpose == Payment.PURPOSE_STARTER:
        from workshop.models import Workshop, WorkshopSmsSubscription
        from workshop.sms_services import get_sms_plan, request_sms_subscription

        workshop = Workshop.objects.filter(pk=payment.object_id).first()
        if not workshop:
            return
        meta = payment.metadata or {}
        plan_id = meta.get('plan_id') or 'starter'
        subscription_id = meta.get('subscription_id')
        subscription = None
        if subscription_id:
            subscription = WorkshopSmsSubscription.objects.filter(pk=subscription_id).first()
        if not subscription:
            subscription, _ = request_sms_subscription(workshop, plan_id)
        if subscription:
            plan = get_sms_plan(subscription.plan_id) or {}
            subscription.status = WorkshopSmsSubscription.STATUS_ACTIVE
            subscription.activated_at = timezone.now()
            subscription.paid_until = timezone.localdate() + timedelta(days=30)
            subscription.monthly_sms_limit = plan.get('monthly_limit', subscription.monthly_sms_limit)
            subscription.monthly_price = plan.get('monthly_price', subscription.monthly_price)
            subscription.payment_note = f'starter:{payment.ref_id or payment.authority}'
            subscription.save()
        if meta.get('include_featured', True):
            # Starter pack grants featured even if review threshold not met yet
            workshop.is_featured = True
            workshop.listing_tier = Workshop.TIER_FEATURED
            workshop.featured_until = timezone.now() + timedelta(days=30)
            workshop.save(update_fields=['is_featured', 'listing_tier', 'featured_until'])
        return


def success_message_for(payment):
    if payment.purpose == Payment.PURPOSE_GPS:
        return 'پرداخت سفارش GPS موفق بود. تیم مکانیک همراه برای ارسال و نصب با شما هماهنگ می‌کند.'
    if payment.purpose == Payment.PURPOSE_SMS:
        return 'اشتراک پیامک فعال شد. از بخش پیامک می‌توانید مشتریانتان را دعوت کنید.'
    if payment.purpose == Payment.PURPOSE_FEATURED:
        return 'لیست ویژه ۳۰ روزه فعال شد. کارگاه شما در جستجوی مشتریان اولویت دارد.'
    if payment.purpose == Payment.PURPOSE_STARTER:
        return (
            'پکیج شروع فعال شد: اشتراک پیامک + ۳۰ روز لیست ویژه. '
            'قدم بعدی: از بخش «دعوت مشتری» لینک و QR را برای مشتریانتان بفرستید.'
        )
    return 'پرداخت با موفقیت انجام شد.'


def start_payment_for_gps_order(request, order):
    payment = create_payment(
        user=request.user,
        purpose=Payment.PURPOSE_GPS,
        object_id=order.pk,
        amount=order.total_price,
        description=f'سفارش ردیاب GPS #{order.pk}',
        metadata={'order_id': order.pk},
    )
    return request_gateway_redirect(request, payment)


def start_payment_for_sms_subscription(request, subscription):
    payment = create_payment(
        user=request.user,
        purpose=Payment.PURPOSE_SMS,
        object_id=subscription.pk,
        amount=subscription.monthly_price,
        description=f'اشتراک پیامک {subscription.plan_id}',
        metadata={'subscription_id': subscription.pk, 'workshop_id': subscription.workshop_id},
    )
    return request_gateway_redirect(request, payment)


def start_payment_for_featured(request, workshop, amount):
    payment = create_payment(
        user=request.user,
        purpose=Payment.PURPOSE_FEATURED,
        object_id=workshop.pk,
        amount=amount,
        description=f'لیست ویژه کارگاه #{workshop.pk}',
        metadata={'workshop_id': workshop.pk},
    )
    return request_gateway_redirect(request, payment)


def success_redirect_for(payment):
    if payment.status == Payment.STATUS_PAID:
        return reverse('payments:success', kwargs={'pk': payment.pk})
    if payment.purpose == Payment.PURPOSE_GPS:
        return reverse('tools:gps-index')
    if payment.purpose == Payment.PURPOSE_SMS:
        return reverse('workshop:sms-panel')
    if payment.purpose in (Payment.PURPOSE_FEATURED, Payment.PURPOSE_STARTER):
        return reverse('workshop:invite')
    return '/'


def next_action_for(payment):
    """CTA used on the dedicated success page."""
    if payment.purpose == Payment.PURPOSE_GPS:
        return {
            'title': 'پیگیری سفارش GPS',
            'url_name': 'tools:gps-index',
            'hint': 'تیم پشتیبانی برای نصب با شما هماهنگ می‌کند.',
        }
    if payment.purpose == Payment.PURPOSE_SMS:
        return {
            'title': 'ارسال دعوت به مشتریان',
            'url_name': 'workshop:invite',
            'hint': 'از QR و لینک دعوت برای آوردن مشتری به اپ استفاده کنید.',
        }
    if payment.purpose in (Payment.PURPOSE_FEATURED, Payment.PURPOSE_STARTER):
        return {
            'title': 'دعوت مشتری',
            'url_name': 'workshop:invite',
            'hint': 'لیست ویژه فعال شد؛ مشتریانتان را با QR دعوت کنید.',
        }
    return {
        'title': 'بازگشت',
        'url_name': None,
        'hint': '',
    }
