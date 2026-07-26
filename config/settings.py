"""
Mechanic Hamrah — Django settings
"""

from pathlib import Path
import os
from django.contrib.messages import constants as messages
from django.urls import reverse_lazy


# Build paths inside the project like this: BASE_DIR / 'subdir'.
BASE_DIR = Path(__file__).resolve().parent.parent

# ------------------------- Configs -------------------------
# ------------------------------------------------------------
SECRET_KEY = os.getenv('SECRET_KEY', 'SECRET_KEY is not set.')
DEBUG = os.getenv('DEBUG', 'DEBUG is not set.')
DB_ENGINE = os.getenv('DB_ENGINE', 'sqlite3')

DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

# Silence known third-party check (ckeditor 4 EOL; project still uses it in main app)
SILENCED_SYSTEM_CHECKS = ['ckeditor.W001']

ALLOWED_HOSTS = ['127.0.0.1', 'localhost']

CSRF_TRUSTED_ORIGINS = []



# ------------------------- Application definition -------------------------
# ------------------------------------------------------------
THIRD_PARTY_APPS = [
    'admin_interface',
    'colorfield',
    'django_jalali',
    'jalali_date',
    'django.contrib.humanize',
    'crispy_forms',
    'widget_tweaks',
    'ckeditor',
    'sorl.thumbnail',
    'django_crontab',
    'corsheaders',
    'rest_framework',
    'rest_framework_simplejwt',
    'pwa', 
    'django_filters',
    'import_export',
    'channels', 
    'daphne',
    'simple_history',
    'django_ckeditor_5',
    'storages',
]

DEFAULT_DJANGO_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'django.contrib.sitemaps',
]

LOCAL_APPS = [
    'accounts',
    'main',
    'intro',
    'chat',
    'blog',
    'bale_chat',
    'workshop',
    'tools',
    'tracking',
    'payments',
    'api',
    'notifications',
]

INSTALLED_APPS = THIRD_PARTY_APPS + DEFAULT_DJANGO_APPS + LOCAL_APPS


# ------------------------- DATABASE -------------------------
# ------------------------------------------------------------
DATABASES = {}


if DEBUG and DB_ENGINE == 'sqlite3':
    DATABASES['default'] = {
                'ENGINE': 'django.db.backends.sqlite3',
                'NAME': os.path.join('db.sqlite3'),
    }
else:
    DATABASES['default'] = {
            'ENGINE': 'django.db.backends.postgresql',
    }




MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'corsheaders.middleware.CorsMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',

    # Admin Access 
    'accounts.middlewares.AdminUserMiddleWare',
    # /Admin Access 

    'simple_history.middleware.HistoryRequestMiddleware',
]

# CORS_ORIGIN_ALLOW_ALL=True
CORS_ALLOW_ALL_ORIGINS = os.getenv('PRODUCTION') != 'True'
CORS_ALLOWED_ORIGINS = os.getenv('CORS_ALLOWED_ORIGINS', '').split(',') if os.getenv('CORS_ALLOWED_ORIGINS') else []

from datetime import timedelta

REST_FRAMEWORK = {
    'DEFAULT_AUTHENTICATION_CLASSES': (
        'rest_framework_simplejwt.authentication.JWTAuthentication',
        'rest_framework.authentication.SessionAuthentication',
    ),
    'DEFAULT_PERMISSION_CLASSES': (
        'rest_framework.permissions.IsAuthenticated',
    ),
    'DEFAULT_PAGINATION_CLASS': 'rest_framework.pagination.PageNumberPagination',
    'PAGE_SIZE': 20,
    'DEFAULT_RENDERER_CLASSES': [
        'rest_framework.renderers.JSONRenderer',
        'rest_framework.renderers.BrowsableAPIRenderer',
    ],
}

SIMPLE_JWT = {
    'ACCESS_TOKEN_LIFETIME': timedelta(days=7),
    'REFRESH_TOKEN_LIFETIME': timedelta(days=30),
    'ROTATE_REFRESH_TOKENS': True,
}


ROOT_URLCONF = 'config.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [BASE_DIR / 'templates'],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.debug',
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
                
                # Custom context_processors
                'main.context_processors.site_settings',
                'main.context_processors.others',
                'chat.context_processors.unread_messages',
                'accounts.mh_app.mh_app_context',
                # /Custom context_processors
            ],
        },
    },
]


WSGI_APPLICATION = 'config.wsgi.application'
ASGI_APPLICATION = 'config.asgi.application'




# ------------------------- Chat settings -------------------------
# ------------------------------------------------------------


CHANNEL_LAYERS = {
    "default": {
        "BACKEND": "channels_redis.core.RedisChannelLayer",
        "CONFIG": {
            "hosts": [os.environ.get("REDIS_URL", "redis://127.0.0.1:6379/1")],
        },
    },
}

_redis_cache_url = os.environ.get('REDIS_CACHE_URL', os.environ.get('REDIS_URL', ''))
if _redis_cache_url:
    CACHES = {
        'default': {
            'BACKEND': 'django.core.cache.backends.redis.RedisCache',
            'LOCATION': _redis_cache_url.replace('/1', '/2') if _redis_cache_url.endswith('/1') else _redis_cache_url,
            'KEY_PREFIX': 'mh',
            'TIMEOUT': 300,
        }
    }
else:
    CACHES = {
        'default': {
            'BACKEND': 'django.core.cache.backends.locmem.LocMemCache',
            'LOCATION': 'mh-default',
        }
    }

TOROB_API_BASE = os.getenv('TOROB_API_BASE', 'https://api.torob.com/v4/')
TOROB_API_TIMEOUT = int(os.getenv('TOROB_API_TIMEOUT', '12'))
TOROB_CACHE_TTL_SEARCH = int(os.getenv('TOROB_CACHE_TTL_SEARCH', '1800'))
TOROB_CACHE_TTL_DETAILS = int(os.getenv('TOROB_CACHE_TTL_DETAILS', '3600'))
TOROB_SYNC_MAX_OFFERS = int(os.getenv('TOROB_SYNC_MAX_OFFERS', '8'))
TOROB_PART_SYNC_TTL = int(os.getenv('TOROB_PART_SYNC_TTL', '21600'))
TOROB_MIN_REQUEST_INTERVAL = float(os.getenv('TOROB_MIN_REQUEST_INTERVAL', '1.5'))
TOROB_PROXY = os.getenv('TOROB_PROXY', '')
TOROB_STALE_CACHE_TTL = int(os.getenv('TOROB_STALE_CACHE_TTL', '604800'))
TOROB_CAPTCHA_COOLDOWN = int(os.getenv('TOROB_CAPTCHA_COOLDOWN', '300'))
TOROB_USER_AGENT = os.getenv(
    'TOROB_USER_AGENT',
    'Mozilla/5.0 (Linux; Android 13; Pixel 7) AppleWebKit/537.36 '
    '(KHTML, like Gecko) Chrome/122.0.0.0 Mobile Safari/537.36',
)

# Force chat transport to HTTP fallback (disable WS attempts) when needed.
CHAT_FORCE_HTTP_FALLBACK = os.getenv('CHAT_FORCE_HTTP_FALLBACK', 'False').lower() in ('1', 'true', 'yes', 'on')

# ------------------------- Password validation -------------------------
# ------------------------------------------------------------
AUTH_PASSWORD_VALIDATORS = [
    {
        'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator',
    },
]


# ------------------------- Internationalization -------------------------
# ------------------------------------------------------------
LANGUAGE_CODE = 'fa-ir'

TIME_ZONE = 'Asia/Tehran'

USE_I18N = True

USE_L10N = True

USE_TZ = True


# ------------------------- STATIC -------------------------
# ------------------------------------------------------------
STATIC_URL = '/static/'
STATIC_ROOT = os.path.join(BASE_DIR, "static")
STATICFILES_DIRS = [
        os.path.join(BASE_DIR, "config/sdo_staticfiles"),
        os.path.join(BASE_DIR, "config/mh_staticfiles"),
]


# ------------------------- MEDIA -------------------------
# ------------------------------------------------------------
MEDIA_URL = '/media/'
MEDIA_ROOT = os.path.join(BASE_DIR, "media")

# Multipart uploads (e.g. WorkTaskAttachment). Django default DATA_UPLOAD_MAX_MEMORY_SIZE is ~2.5 MiB;
# larger bodies can trigger RequestDataTooBig → HTTP 400 with an empty body before the view runs.
# Validator allows ~40 MB files; keep headroom for multipart overhead.
DATA_UPLOAD_MAX_MEMORY_SIZE = 52428800  # 50 MiB
FILE_UPLOAD_MAX_MEMORY_SIZE = 10485760  # 10 MiB in memory before spooling to disk
DATA_UPLOAD_MAX_NUMBER_FIELDS = 10000


# ------------------- Other Configs --------------------
# ------------------------------------------------------

AUTH_USER_MODEL = 'accounts.User'


KAVENEGAR_API_KEY = os.getenv('KAVENEGAR_API_KEY', '')
WORKSHOP_MONTHLY_SMS_QUOTA = int(os.getenv('WORKSHOP_MONTHLY_SMS_QUOTA', '30'))
WORKSHOP_SMS_SUPPORT_PHONE = os.getenv('WORKSHOP_SMS_SUPPORT_PHONE', '02140443660')
WORKSHOP_SMS_PLANS = [
    {
        'id': 'starter',
        'name': 'پایه',
        'monthly_limit': 300,
        'monthly_price': 199000,
        'description': 'مناسب کارگاه‌های کوچک — حدود ۳۰۰ پیامک در ماه برای یادآور و دعوت به اپ',
    },
    {
        'id': 'standard',
        'name': 'استاندارد',
        'monthly_limit': 1000,
        'monthly_price': 499000,
        'description': 'ارسال منظم به مشتریان، یادآور سرویس و کمپین‌های فصلی',
    },
    {
        'id': 'pro',
        'name': 'حرفه‌ای',
        'monthly_limit': 3000,
        'monthly_price': 990000,
        'description': 'ارسال انبوه و کمپین‌های مکرر برای کارگاه‌های پرترافیک',
    },
]
GPS_INGEST_SECRET = os.getenv('GPS_INGEST_SECRET', '')
LIARA_API_KEY = os.getenv('LIARA_API_KEY', 'None')

# FCM (Firebase Cloud Messaging)
FCM_SERVICE_ACCOUNT_JSON = os.environ.get("FCM_SERVICE_ACCOUNT_JSON", "")

# ZarinPal Payment Gateway
ZARINPAL_MERCHANT_ID = os.environ.get("ZARINPAL_MERCHANT_ID", "")
ZARINPAL_SANDBOX = os.environ.get("ZARINPAL_SANDBOX", "1") not in ("0", "false", "False")

FEATURED_LISTING_PRICE = int(os.environ.get("FEATURED_LISTING_PRICE", "299000"))
STARTER_PACK_PRICE = int(os.environ.get("STARTER_PACK_PRICE", "399000"))
STARTER_PACK_SMS_PLAN = os.environ.get("STARTER_PACK_SMS_PLAN", "starter")
MH_OTP_TEMPLATE = os.environ.get("MH_OTP_TEMPLATE", "mechanic-hamrah-login")

# Optional OpenAI-compatible customer AI (symptoms / service book / OBD guide)
MH_AI_API_KEY = os.environ.get('MH_AI_API_KEY', '')
MH_AI_BASE_URL = os.environ.get('MH_AI_BASE_URL', 'https://api.openai.com/v1')
MH_AI_MODEL = os.environ.get('MH_AI_MODEL', 'gpt-4o-mini')
MH_AI_RATE_LIMIT_PER_HOUR = int(os.environ.get('MH_AI_RATE_LIMIT_PER_HOUR', '30'))

# Daily reminder SMS (requires django-crontab: python manage.py crontab add)
CRONJOBS = [
    ('15 8 * * *', 'django.core.management.call_command', ['send_service_reminders']),
]

X_FRAME_OPTIONS = 'SAMEORIGIN'


MESSAGE_TAGS = {
    messages.DEBUG: 'info',
    messages.INFO: 'info',
    messages.SUCCESS: 'success',
    messages.WARNING: 'warning',
    messages.ERROR: 'danger',
}

# LOGIN_URL = reverse_lazy('accounts:login')
LOGOUT_REDIRECT_URL = '/'

CRISPY_TEMPLATE_PACK = 'bootstrap4'


# ckeditor
CKEDITOR_UPLOAD_PATH = "ckeditor/uploads/"
CKEDITOR_CONFIGS = {
    'default': {
        'toolbar': 'full',
    },
}
# /ckeditor

DEFAULT_PAGINATE_NUMBER = 10



# ------------------------- EMAIL -------------------------
# ------------------------------------------------------------
if os.getenv('DB_ENGINE', 'DB_ENGINE is not set.') == 'sqlite3':
    EMAIL_BACKEND = 'django.core.mail.backends.console.EmailBackend'
else:
    EMAIL_BACKEND = 'django.core.mail.backends.smtp.EmailBackend'

EMAIL_HOST = os.getenv('EMAIL_HOST')
EMAIL_HOST_USER = os.getenv('EMAIL_HOST_USER')
EMAIL_HOST_PASSWORD = os.getenv('EMAIL_HOST_PASSWORD')
EMAIL_PORT = os.getenv('EMAIL_PORT', '')
EMAIL_USE_TLS = os.getenv('EMAIL_USE_TLS')
DEFAULT_FROM_EMAIL = os.getenv('DEFAULT_FROM_EMAIL')


# ------------------------- PWA -------------------------
# ------------------------------------------------------------
# pwa configs
PWA_APP_NAME = 'مکانیک همراه'
PWA_APP_DESCRIPTION = 'پلتفرم مدیریت تعمیرگاه و ابزارهای خودرو'
PWA_APP_THEME_COLOR = '#0B1F33'
PWA_APP_BACKGROUND_COLOR = '#0B1F33'
PWA_APP_DISPLAY = 'standalone'
PWA_APP_SCOPE = '/'
PWA_APP_ORIENTATION = 'any'
PWA_APP_START_URL = '/'
PWA_APP_STATUS_BAR_COLOR = 'black-translucent'
PWA_APP_ICONS = [
	{
		'src': '/static/intro/img/logo/mh-app-icon.png',
		'sizes': '160x160'
	}
]
PWA_APP_ICONS_APPLE = [
	{
		'src': '/static/intro/img/logo/mh-app-icon.png',
		'sizes': '160x160'
	}
]
PWA_APP_SPLASH_SCREEN = [
	{
		'src': '/static/intro/img/logo/mh-app-icon.png',
		'media': '(device-width: 320px) and (device-height: 568px) and (-webkit-device-pixel-ratio: 2)'
	}
]
PWA_APP_DIR = 'rtl'
PWA_APP_LANG = 'fa-IR'
PWA_SERVICE_WORKER_PATH = os.path.join(BASE_DIR, 'config', 'sdo_staticfiles', 'pwa', 'js', 'serviceworker.js')


# TWA / Play Store — Digital Asset Links (.well-known/assetlinks.json)
# بعد از ساخت اپ با Bubblewrap یا PWABuilder، package_name و SHA-256 keystore را اینجا بگذار.
# مثال env: TWA_ANDROID_PACKAGE_NAME=ir.mechanichamrah.app
# TWA_ANDROID_SHA256_CERT_FINGERPRINTS=AA:BB:...:FF,CC:DD:...:EE
TWA_ANDROID_PACKAGE_NAME = os.getenv('TWA_ANDROID_PACKAGE_NAME', '').strip()
TWA_ANDROID_SHA256_CERT_FINGERPRINTS = [
    fp.strip()
    for fp in os.getenv('TWA_ANDROID_SHA256_CERT_FINGERPRINTS', '').split(',')
    if fp.strip()
]


customColorPalette = [
        {
            'color': 'hsl(4, 90%, 58%)',
            'label': 'Red'
        },
        {
            'color': 'hsl(340, 82%, 52%)',
            'label': 'Pink'
        },
        {
            'color': 'hsl(291, 64%, 42%)',
            'label': 'Purple'
        },
        {
            'color': 'hsl(262, 52%, 47%)',
            'label': 'Deep Purple'
        },
        {
            'color': 'hsl(231, 48%, 48%)',
            'label': 'Indigo'
        },
        {
            'color': 'hsl(207, 90%, 54%)',
            'label': 'Blue'
        },
    ]

CKEDITOR_5_CONFIGS = {
    'default': {
        'language': 'fa',
        'toolbar': [
            'undo', 'redo', 'preview',
            '|', 'heading',
            '|', 'fontfamily', 'fontsize', 'fontColor', 'fontBackgroundColor',
            '|', 'bold', 'italic', 'strikethrough', 'subscript', 'superscript', 'code',
            '-',
            '|', 'alignment',
            'link', 'uploadImage', 'blockQuote', 'codeBlock',
            '|', 'bulletedList', 'numberedList', 'todoList', 'outdent', 'indent'
        ],

    },
    'extends': {
        'blockToolbar': [
            'paragraph', 'heading1', 'heading2', 'heading3', 'heading4', 'heading5', 'heading6',
            '|',
            'bulletedList', 'numberedList',
            '|',
            'blockQuote',
        ],
        'toolbar': ['heading', '|', 'outdent', 'indent', '|', 'bold', 'italic', 'link', 'underline', 'strikethrough',
        'code','subscript', 'superscript', 'highlight', '|', 'codeBlock', 'sourceEditing', 'insertImage',
                    'bulletedList', 'numberedList', 'todoList', '|',  'blockQuote', 'imageUpload', '|',
                    'fontSize', 'fontFamily', 'fontColor', 'fontBackgroundColor', 'mediaEmbed', 'removeFormat',
                    'insertTable',],
        'image': {
            'toolbar': ['imageTextAlternative', '|', 'imageStyle:alignLeft',
                        'imageStyle:alignRight', 'imageStyle:alignCenter', 'imageStyle:side',  '|'],
            'styles': [
                'full',
                'side',
                'alignLeft',
                'alignRight',
                'alignCenter',
            ]

        },
        'table': {
            'contentToolbar': [ 'tableColumn', 'tableRow', 'mergeTableCells',
            'tableProperties', 'tableCellProperties' ],
            'tableProperties': {
                'borderColors': customColorPalette,
                'backgroundColors': customColorPalette
            },
            'tableCellProperties': {
                'borderColors': customColorPalette,
                'backgroundColors': customColorPalette
            }
        },
        'heading' : {
            'options': [
                { 'model': 'paragraph', 'title': 'Paragraph', 'class': 'ck-heading_paragraph' },
                { 'model': 'heading1', 'view': 'h1', 'title': 'Heading 1', 'class': 'ck-heading_heading1' },
                { 'model': 'heading2', 'view': 'h2', 'title': 'Heading 2', 'class': 'ck-heading_heading2' },
                { 'model': 'heading3', 'view': 'h3', 'title': 'Heading 3', 'class': 'ck-heading_heading3' },
                { 'model': 'heading4', 'view': 'h4', 'title': 'Heading 4', 'class': 'ck-heading_heading4' },
                { 'model': 'heading5', 'view': 'h5', 'title': 'Heading 5', 'class': 'ck-heading_heading5' },
                { 'model': 'heading6', 'view': 'h6', 'title': 'Heading 6', 'class': 'ck-heading_heading6' },
            ]
        }
    },
    'list': {
        'properties': {
            'styles': 'true',
            'startIndex': 'true',
            'reversed': 'true',
        }
    }
}


# STORAGE 
# LIARA_ENDPOINT    = os.getenv("LIARA_ENDPOINT", 'https://storage.iran.liara.space')
# LIARA_BUCKET_NAME = os.getenv("LIARA_BUCKET_NAME", 'sdo')
# LIARA_ACCESS_KEY  = os.getenv("LIARA_ACCESS_KEY", 'oi0lfdfm2tclv8e3')
# LIARA_SECRET_KEY  = os.getenv("LIARA_SECRET_KEY", 'e23c1b42-079d-4e47-9fbe-30add6bb2b06')


# S3 Settings Based on AWS (optional)
# AWS_ACCESS_KEY_ID       = LIARA_ACCESS_KEY
# AWS_SECRET_ACCESS_KEY   = LIARA_SECRET_KEY
# AWS_STORAGE_BUCKET_NAME = LIARA_BUCKET_NAME
# AWS_S3_ENDPOINT_URL     = LIARA_ENDPOINT
# AWS_S3_REGION_NAME      = 'us-east-1' 
# DEFAULT_FILE_STORAGE = 'storages.backends.s3.S3Storage'

# Serve media with permanent, public URLs (no expiring querystrings)
# AWS_QUERYSTRING_AUTH = False
# AWS_S3_CUSTOM_DOMAIN = 'storage.iran.liara.space'
# AWS_S3_URL_PROTOCOL = 'https:'


# Django-storages configuration
# STORAGES = {
# #   "default": {
# #       "BACKEND": "storages.backends.s3.S3Storage",
# #   },
#   "staticfiles": {
#       "BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage",
#   },
# }




SESSION_ENGINE = 'django.contrib.sessions.backends.db'
SESSION_COOKIE_AGE = 60 * 60 * 24 * 30
SESSION_EXPIRE_AT_BROWSER_CLOSE = False
SESSION_COOKIE_SECURE = os.getenv('PRODUCTION', '').lower() == 'true'
SESSION_COOKIE_HTTPONLY = True  # Prevent JavaScript access to session cookie
SESSION_COOKIE_SAMESITE = 'Lax'  # Protect against CSRF


SESSION_COOKIE_NAME = 'mh_sessionid'
CSRF_COOKIE_NAME = 'mh_csrftoken'




BOT_TOKEN = "1659948040:OuQr882mdgovZRzsmMsQLtbAAXc7c3RGBJI"
