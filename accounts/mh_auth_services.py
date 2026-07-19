import os
import uuid

from django.contrib.auth import login
from django.core.cache import cache
from django.db.models import Q
from django.utils import timezone

from accounts.forms import MHPhoneForm, MHRegisterForm, MHWorkshopRegisterForm
from accounts.models import CustomerProfile, User, VerifyCode, WorkshopOwnerProfile
from main.utils import send_sms


OTP_MAX_ATTEMPTS = 5
OTP_LOCK_DURATION = 10 * 60
OTP_EXPIRY_SECONDS = 3 * 60


def get_otp_lock_cache_key(user_id: int) -> str:
    return f"otp_lock_{user_id}"


def get_otp_attempts_cache_key(user_id: int) -> str:
    return f"otp_attempts_{user_id}"


def is_otp_locked(user_id: int) -> bool:
    return cache.get(get_otp_lock_cache_key(user_id)) is not None


def get_remaining_lock_seconds(user_id: int) -> int:
    ttl = cache.ttl(get_otp_lock_cache_key(user_id))
    return ttl if ttl and ttl > 0 else 0


def record_failed_attempt(user_id: int) -> int:
    attempts_key = get_otp_attempts_cache_key(user_id)
    attempts = cache.get(attempts_key, 0) + 1
    cache.set(attempts_key, attempts, OTP_LOCK_DURATION)

    if attempts >= OTP_MAX_ATTEMPTS:
        cache.set(get_otp_lock_cache_key(user_id), True, OTP_LOCK_DURATION)
        cache.delete(attempts_key)
        return 0

    return OTP_MAX_ATTEMPTS - attempts


def clear_otp_state(user_id: int):
    cache.delete(get_otp_lock_cache_key(user_id))
    cache.delete(get_otp_attempts_cache_key(user_id))


def mh_session_token(user, flow_type):
    prefix = 'temp_ws_' if flow_type == 'workshop' else 'temp_cust_'
    return f"{prefix}{user.pk}"


def mh_otp_subject(flow_type):
    return 'workshop_login' if flow_type == 'workshop' else 'customer_login'


def resolve_user_from_session_token(session_token: str):
    if not session_token:
        return None, None

    if session_token.startswith("temp_cust_"):
        subject = "customer_login"
        try:
            user_id = int(session_token[len("temp_cust_"):])
        except (ValueError, TypeError):
            return None, None
    elif session_token.startswith("temp_ws_"):
        subject = "workshop_login"
        try:
            user_id = int(session_token[len("temp_ws_"):])
        except (ValueError, TypeError):
            return None, None
    else:
        return None, None

    try:
        user = User.objects.get(pk=user_id)
    except User.DoesNotExist:
        return None, None

    return user, subject


def get_user_by_phone(phone):
    return User.objects.filter(Q(phone=phone) | Q(username=phone)).first()


def get_user_for_mh_flow(phone, flow_type):
    user = get_user_by_phone(phone)
    if not user:
        return None

    has_customer = CustomerProfile.objects.filter(user=user).exists()
    has_workshop = WorkshopOwnerProfile.objects.filter(user=user).exists()

    if flow_type == 'customer':
        if has_customer:
            return user
        if has_workshop:
            return 'wrong_type'
    else:
        if has_workshop:
            return user
        if has_customer:
            return 'wrong_type'
    return None


def ensure_mh_profile(user, phone, national_id, flow_type, business_name=''):
    if flow_type == 'workshop':
        profile_model = WorkshopOwnerProfile
        other_model = CustomerProfile
    else:
        profile_model = CustomerProfile
        other_model = WorkshopOwnerProfile

    if other_model.objects.filter(user=user).exists():
        return None, 'این شماره با نوع حساب دیگری ثبت شده است.'

    if User.objects.filter(national_id=national_id).exclude(pk=user.pk).exists():
        return None, 'این کد ملی قبلاً ثبت شده است.'

    profile, created = profile_model.objects.get_or_create(
        user=user,
        defaults={'phone': phone, 'national_id': national_id},
    )
    if not created:
        if profile.is_verified:
            return None, 'این شماره قبلاً ثبت شده. لطفاً وارد شوید.'
        profile.phone = phone
        profile.national_id = national_id
        profile.save(update_fields=['phone', 'national_id'])

    user.phone = phone
    user.national_id = national_id
    if flow_type == 'workshop' and business_name:
        user.first_name = business_name

    if not user.email:
        base_email = f'{phone}@mechanichamrah.local'
        if not User.objects.filter(email=base_email).exclude(pk=user.pk).exists():
            user.email = base_email

    if user.username != phone and not User.objects.filter(username=phone).exclude(pk=user.pk).exists():
        user.username = phone

    user.save()
    return user, None


def create_or_get_mh_user(phone, national_id, flow_type, business_name=''):
    user = get_user_by_phone(phone)
    if user:
        return ensure_mh_profile(user, phone, national_id, flow_type, business_name)

    if User.objects.filter(national_id=national_id).exists():
        return None, 'این کد ملی قبلاً ثبت شده است.'

    email = f'{phone}@mechanichamrah.local'
    if User.objects.filter(email=email).exists():
        email = f'{phone}+{uuid.uuid4().hex[:8]}@mechanichamrah.local'

    user = User(
        username=phone,
        phone=phone,
        national_id=national_id,
        email=email,
        first_name=business_name if flow_type == 'workshop' else '',
    )
    user.set_unusable_password()
    user.save()
    return ensure_mh_profile(user, phone, national_id, flow_type, business_name)


def send_mh_otp(user, flow_type):
    from django.conf import settings

    subject = mh_otp_subject(flow_type)
    VerifyCode.objects.filter(user=user, subject=subject, status=1).update(status=0)
    verify_code = VerifyCode.objects.create(user=user, subject=subject)
    data = {
        'receptor': user.phone,
        'token': verify_code.code,
        'template': getattr(settings, 'MH_OTP_TEMPLATE', 'mechanic-hamrah-login'),
    }
    return send_sms(data, 'phone_verify', user), verify_code


def _validate_register_form(flow_type, data):
    form_class = MHWorkshopRegisterForm if flow_type == 'workshop' else MHRegisterForm
    form = form_class(data)
    if not form.is_valid():
        first_error = next(iter(form.errors.values()))[0]
        return None, first_error
    return form.cleaned_data, None


def _validate_login_form(data):
    form = MHPhoneForm(data)
    if not form.is_valid():
        first_error = next(iter(form.errors.values()))[0]
        return None, first_error
    return form.cleaned_data, None


def request_otp_register(flow_type, data):
    cleaned, error = _validate_register_form(flow_type, data)
    if error:
        return {'success': False, 'error': error, 'status': 400}

    phone = cleaned['phone']
    national_id = cleaned['national_id']
    business_name = cleaned.get('business_name', '')

    user, error = create_or_get_mh_user(phone, national_id, flow_type, business_name)
    if error:
        return {'success': False, 'error': error, 'status': 400}

    return _send_otp_and_token(user, flow_type)


def request_otp_login(flow_type, data):
    cleaned, error = _validate_login_form(data)
    if error:
        return {'success': False, 'error': error, 'status': 400}

    phone = cleaned['phone']
    existing = get_user_for_mh_flow(phone, flow_type)

    if not existing or existing == 'wrong_type':
        return {
            'success': False,
            'error': 'حسابی با این شماره یافت نشد. ابتدا ثبت‌نام کنید.',
            'status': 404,
        }

    user = existing
    profile = (
        user.workshop_owner_profile if flow_type == 'workshop'
        else user.customer_profile
    )
    if not profile.is_verified:
        return {
            'success': False,
            'error': 'حساب شما تأیید نشده. لطفاً ثبت‌نام را تکمیل کنید.',
            'status': 400,
        }

    return _send_otp_and_token(user, flow_type)


def _send_otp_and_token(user, flow_type):
    if is_otp_locked(user.pk):
        remaining = get_remaining_lock_seconds(user.pk)
        minutes = (remaining + 59) // 60
        return {
            'success': False,
            'error': f'حساب شما موقتاً قفل شده. {minutes} دقیقه دیگر تلاش کنید.',
            'status': 429,
            'is_locked': True,
        }

    sent, _ = send_mh_otp(user, flow_type)
    if not sent and os.getenv('PRODUCTION') == 'True':
        return {'success': False, 'error': 'خطا در ارسال پیامک. لطفاً دوباره تلاش کنید.', 'status': 500}

    return {
        'success': True,
        'session_token': mh_session_token(user, flow_type),
        'phone': user.phone,
        'otp_expires_in': OTP_EXPIRY_SECONDS,
        'status': 200,
    }


def verify_otp(flow_type, session_token, otp_code):
    subject_expected = mh_otp_subject(flow_type)

    if not session_token or not otp_code:
        return {'success': False, 'error': 'لطفاً کد تأیید را وارد کنید.', 'status': 400}

    user, subject = resolve_user_from_session_token(session_token)
    if user is None or subject != subject_expected:
        return {'success': False, 'error': 'توکن جلسه نامعتبر است.', 'status': 400}

    if is_otp_locked(user.pk):
        remaining = get_remaining_lock_seconds(user.pk)
        minutes = (remaining + 59) // 60
        return {
            'success': False,
            'error': f'حساب شما به مدت {minutes} دقیقه قفل شده است.',
            'status': 429,
            'is_locked': True,
        }

    verify_qs = VerifyCode.objects.filter(user=user, subject=subject, status=1).order_by('-created_at')
    if not verify_qs.exists():
        return {'success': False, 'error': 'کد تأیید یافت نشد یا منقضی شده است.', 'status': 400}

    verify = verify_qs.first()
    otp_age = (timezone.now() - verify.created_at).total_seconds()
    if otp_age > OTP_EXPIRY_SECONDS:
        verify.status = 0
        verify.save(update_fields=['status'])
        return {'success': False, 'error': 'کد تأیید منقضی شده است. لطفاً دوباره درخواست کد دهید.', 'status': 400}

    if verify.code != otp_code.strip():
        verify.attempts += 1
        verify.save(update_fields=['attempts'])
        remaining_attempts = record_failed_attempt(user.pk)

        if remaining_attempts == 0:
            return {
                'success': False,
                'error': 'کد تأیید اشتباه است. حساب شما به مدت ۱۰ دقیقه قفل شد.',
                'status': 429,
                'is_locked': True,
            }

        return {
            'success': False,
            'error': f'کد تأیید اشتباه است. {remaining_attempts} تلاش دیگر باقی مانده است.',
            'status': 400,
            'remaining_attempts': remaining_attempts,
        }

    verify.status = 2
    verify.attempts += 1
    verify.save(update_fields=['status', 'attempts'])
    clear_otp_state(user.pk)

    if subject == 'customer_login':
        try:
            profile = user.customer_profile
            profile.is_verified = True
            profile.save(update_fields=['is_verified'])
        except CustomerProfile.DoesNotExist:
            return {'success': False, 'error': 'پروفایل مشتری یافت نشد.', 'status': 400}
        user_type = 'customer'
    else:
        try:
            profile = user.workshop_owner_profile
            profile.is_verified = True
            profile.save(update_fields=['is_verified'])
        except WorkshopOwnerProfile.DoesNotExist:
            return {'success': False, 'error': 'پروفایل کسب‌وکار یافت نشد.', 'status': 400}
        from workshop.services import ensure_workshop_for_owner
        ensure_workshop_for_owner(user)
        user_type = 'workshop'

    user.valid_phone = True
    user.save(update_fields=['valid_phone'])

    return {
        'success': True,
        'user': user,
        'user_type': user_type,
        'status': 200,
    }


def verify_otp_and_login(request, flow_type, session_token, otp_code):
    result = verify_otp(flow_type, session_token, otp_code)
    if result.get('success'):
        login(request, result['user'], backend='django.contrib.auth.backends.ModelBackend')
    return result


def resend_otp(flow_type, session_token):
    user, subject = resolve_user_from_session_token(session_token)
    expected = mh_otp_subject(flow_type)

    if user is None or subject != expected:
        return {'success': False, 'error': 'توکن نامعتبر', 'status': 400}

    if is_otp_locked(user.pk):
        return {'success': False, 'error': 'حساب قفل شده است', 'status': 429}

    sent, _ = send_mh_otp(user, flow_type)
    if not sent and os.getenv('PRODUCTION') == 'True':
        return {'success': False, 'error': 'خطا در ارسال پیامک', 'status': 500}

    return {
        'success': True,
        'otp_expires_in': OTP_EXPIRY_SECONDS,
        'status': 200,
    }


def get_user_type(user):
    if WorkshopOwnerProfile.objects.filter(user=user, is_verified=True).exists():
        return 'workshop'
    if CustomerProfile.objects.filter(user=user, is_verified=True).exists():
        return 'customer'
    return None


def build_user_payload(user):
    user_type = get_user_type(user)
    payload = {
        'id': user.pk,
        'phone': user.phone,
        'national_id': user.national_id,
        'user_type': user_type,
        'first_name': user.first_name or '',
        'is_verified': bool(user_type),
    }
    if user_type == 'workshop':
        profile = getattr(user, 'workshop_owner_profile', None)
        payload['business_name'] = user.first_name or ''
    elif user_type == 'customer':
        profile = getattr(user, 'customer_profile', None)
    else:
        profile = None

    if profile:
        payload['profile_id'] = profile.pk
        payload['is_verified'] = profile.is_verified

    return payload


def login_with_password(request, flow_type, username, password):
    from accounts.forms import MHPasswordLoginForm

    form = MHPasswordLoginForm(data={'username': username, 'password': password})
    if not form.is_valid():
        return {'success': False, 'error': 'نام کاربری و رمز عبور را وارد کنید.'}

    username = form.cleaned_data['username'].strip()
    password = form.cleaned_data['password']

    user_or_flag = get_user_for_mh_flow(username, flow_type)
    if user_or_flag == 'wrong_type':
        other = 'کسب‌وکار' if flow_type == 'customer' else 'مشتری'
        return {
            'success': False,
            'error': f'این حساب مربوط به {other} است. از مسیر ورود مربوط استفاده کنید.',
        }

    user = user_or_flag
    if not user:
        user = User.objects.filter(Q(username=username) | Q(phone=username)).first()

    if not user or not user.check_password(password):
        return {'success': False, 'error': 'نام کاربری یا رمز عبور اشتباه است.'}

    if not user.is_active:
        return {'success': False, 'error': 'حساب کاربری غیرفعال است.'}

    if flow_type == 'customer':
        try:
            profile = user.customer_profile
        except CustomerProfile.DoesNotExist:
            return {'success': False, 'error': 'حساب مشتری برای این کاربر یافت نشد.'}
    else:
        try:
            profile = user.workshop_owner_profile
        except WorkshopOwnerProfile.DoesNotExist:
            return {'success': False, 'error': 'حساب کسب‌وکار برای این کاربر یافت نشد.'}

    if not profile.is_verified:
        return {'success': False, 'error': 'حساب هنوز تأیید نشده است.'}

    login(request, user, backend='django.contrib.auth.backends.ModelBackend')
    return {'success': True, 'user': user}
