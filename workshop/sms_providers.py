import requests

from .models import WorkshopSmsConfig

SMS_PROVIDER_GUIDES = {
    WorkshopSmsConfig.PROVIDER_KAVENEGAR: {
        'title': 'کاوه‌نگار',
        'website': 'https://panel.kavenegar.com',
        'docs': 'https://kavenegar.com/rest.html',
        'fields': [
            {'name': 'api_key', 'label': 'کلید API', 'required': True},
            {'name': 'sender_line', 'label': 'خط ارسال (اختیاری)', 'required': False},
        ],
        'steps': [
            'در سایت کاوه‌نگار ثبت‌نام و پنل را باز کنید.',
            'از منوی «تنظیمات» → «کلید وب‌سرویس (API Key)» کلید را کپی کنید.',
            'در صورت داشتن خط اختصاصی، شماره خط را در فیلد «خط ارسال» وارد کنید.',
            'کلید را در فرم زیر ذخیره کنید و «ارسال تست» را بزنید.',
        ],
    },
    WorkshopSmsConfig.PROVIDER_MELIPAYAMAK: {
        'title': 'ملی‌پیامک',
        'website': 'https://panel.payamak-panel.com',
        'docs': 'https://www.payamak-panel.com/api/',
        'fields': [
            {'name': 'username', 'label': 'نام کاربری پنل', 'required': True},
            {'name': 'api_secret', 'label': 'رمز عبور وب‌سرویس', 'required': True},
            {'name': 'sender_line', 'label': 'شماره خط', 'required': True},
        ],
        'steps': [
            'وارد پنل ملی‌پیامک شوید.',
            'نام کاربری و رمز عبور وب‌سرویس را از بخش «API» بردارید.',
            'شماره خط ارسال تأییدشده را یادداشت کنید.',
            'هر سه مقدار را در فرم ذخیره کنید.',
        ],
    },
    WorkshopSmsConfig.PROVIDER_SMSIR: {
        'title': 'SMS.ir',
        'website': 'https://sms.ir',
        'docs': 'https://sms.ir/docs',
        'fields': [
            {'name': 'api_key', 'label': 'کلید API (X-API-KEY)', 'required': True},
            {'name': 'sender_line', 'label': 'شماره خط', 'required': True},
        ],
        'steps': [
            'در پنل SMS.ir وارد بخش «برنامه‌نویسان» شوید.',
            'کلید API را ایجاد و کپی کنید.',
            'شماره خط فعال را در فیلد خط ارسال وارد کنید.',
            'تنظیمات را ذخیره و پیام تست ارسال کنید.',
        ],
    },
    WorkshopSmsConfig.PROVIDER_IPPANEL: {
        'title': 'IPPanel',
        'website': 'https://ippanel.com',
        'docs': 'https://ippanelcom.github.io/IPPANEL/sms/',
        'fields': [
            {'name': 'api_key', 'label': 'توکن API', 'required': True},
            {'name': 'sender_line', 'label': 'شماره فرستنده', 'required': True},
        ],
        'steps': [
            'در پنل IPPanel به بخش API بروید.',
            'توکن دسترسی (Bearer Token) را بسازید.',
            'شماره خط ارسال را وارد کنید.',
            'توکن و خط را در فرم ذخیره کنید.',
        ],
    },
}


def get_provider_guides():
    return [
        {'provider': key, **value}
        for key, value in SMS_PROVIDER_GUIDES.items()
    ]


def uses_own_sms_panel(workshop):
    config = getattr(workshop, 'sms_config', None)
    return bool(config and config.is_enabled and config.has_credentials())


def _normalize_phone(phone):
    digits = ''.join(c for c in str(phone or '') if c.isdigit())
    if digits.startswith('98') and len(digits) == 12:
        digits = '0' + digits[2:]
    return digits


def send_via_provider(config, phone, message):
    phone = _normalize_phone(phone)
    if not phone:
        return False, 'شماره موبایل نامعتبر است.'

    if config.provider == WorkshopSmsConfig.PROVIDER_KAVENEGAR:
        return _send_kavenegar(config, phone, message)
    if config.provider == WorkshopSmsConfig.PROVIDER_MELIPAYAMAK:
        return _send_melipayamak(config, phone, message)
    if config.provider == WorkshopSmsConfig.PROVIDER_SMSIR:
        return _send_smsir(config, phone, message)
    if config.provider == WorkshopSmsConfig.PROVIDER_IPPANEL:
        return _send_ippanel(config, phone, message)
    return False, 'پنل پیامک پشتیبانی نمی‌شود.'


def _send_kavenegar(config, phone, message):
    params = {'receptor': phone, 'message': message}
    if config.sender_line:
        params['sender'] = config.sender_line
    try:
        response = requests.get(
            f'https://api.kavenegar.com/v1/{config.api_key}/sms/send.json',
            params=params,
            timeout=15,
        )
        if response.status_code == 200:
            return True, ''
        return False, 'پاسخ ناموفق از کاوه‌نگار.'
    except requests.RequestException:
        return False, 'خطا در اتصال به کاوه‌نگار.'


def _send_melipayamak(config, phone, message):
    payload = {
        'username': config.username,
        'password': config.api_secret,
        'to': phone,
        'from': config.sender_line,
        'text': message,
        'isflash': False,
    }
    try:
        response = requests.post(
            'https://rest.payamak-panel.com/api/SendSMS/SendSMS',
            json=payload,
            timeout=15,
        )
        if response.status_code == 200:
            data = response.json()
            if str(data.get('RetStatus')) == '1' or data.get('Value'):
                return True, ''
        return False, 'ارسال از ملی‌پیامک ناموفق بود.'
    except requests.RequestException:
        return False, 'خطا در اتصال به ملی‌پیامک.'


def _send_smsir(config, phone, message):
    if not config.sender_line:
        return False, 'شماره خط برای SMS.ir الزامی است.'
    headers = {'X-API-KEY': config.api_key, 'Content-Type': 'application/json'}
    payload = {
        'lineNumber': config.sender_line,
        'messageText': message,
        'mobiles': [phone],
    }
    try:
        response = requests.post(
            'https://api.sms.ir/v1/send/bulk',
            json=payload,
            headers=headers,
            timeout=15,
        )
        if response.status_code in (200, 201):
            return True, ''
        return False, 'ارسال از SMS.ir ناموفق بود.'
    except requests.RequestException:
        return False, 'خطا در اتصال به SMS.ir.'


def _send_ippanel(config, phone, message):
    if not config.sender_line:
        return False, 'شماره خط برای IPPanel الزامی است.'
    headers = {
        'Authorization': f'Bearer {config.api_key}',
        'Content-Type': 'application/json',
    }
    payload = {
        'originator': config.sender_line,
        'recipient': phone,
        'message': message,
    }
    try:
        response = requests.post(
            'https://api2.ippanel.com/api/v1/sms/send/webservice/single',
            json=payload,
            headers=headers,
            timeout=15,
        )
        if response.status_code in (200, 201):
            return True, ''
        return False, 'ارسال از IPPanel ناموفق بود.'
    except requests.RequestException:
        return False, 'خطا در اتصال به IPPanel.'


def send_platform_kavenegar(api_key, phone, message):
    if not api_key:
        return False, 'کلید پلتفرم تنظیم نشده است.'
    try:
        response = requests.get(
            f'https://api.kavenegar.com/v1/{api_key}/sms/send.json',
            params={'receptor': phone, 'message': message},
            timeout=15,
        )
        if response.status_code == 200:
            return True, ''
        return False, 'ارسال پیامک ناموفق بود.'
    except requests.RequestException:
        return False, 'خطا در اتصال به سرویس پیامک.'
