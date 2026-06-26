"""
Copyright (c) 2020 - present sdo.ir, sdata.ir
Maintainer Erfan Esmaeeli - erffan.com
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
]

LOCAL_APPS = [
    'accounts',
    'reports',
    'sdo',
    'main',
    'crm',
    'intro',
    'services',
    'wallet',
    'chat', 
    'finance',
    'work',
    'notion',
    'blog',
    'files',
    'board',
    'bale_chat',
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
    # 'corsheaders.middleware.CorsMiddleware',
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
LIARA_API_KEY = os.getenv('LIARA_API_KEY', 'None')

# FCM (Firebase Cloud Messaging)
FCM_SERVICE_ACCOUNT_JSON = os.environ.get("FCM_SERVICE_ACCOUNT_JSON", "")

# ZarinPal Payment Gateway
ZARINPAL_MERCHANT_ID = os.environ.get("ZARINPAL_MERCHANT_ID", "")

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
PWA_APP_NAME = 'Sdo'
PWA_APP_DESCRIPTION = "سامانه مدیریتی اس دو"
PWA_APP_THEME_COLOR = '#0077d5'
PWA_APP_BACKGROUND_COLOR = '#0077d5'
PWA_APP_DISPLAY = 'standalone'
PWA_APP_SCOPE = '/'
PWA_APP_ORIENTATION = 'any'
PWA_APP_START_URL = '/dashboard/'
PWA_APP_STATUS_BAR_COLOR = 'default'
PWA_APP_ICONS = [
	{
		'src': '/static/pwa/images/logo160x160.png',
		'sizes': '160x160'
	}
]
PWA_APP_ICONS_APPLE = [
	{
		'src': '/static/pwa/images/logo160x16.png',
		'sizes': '160x160'
	}
]
PWA_APP_SPLASH_SCREEN = [
	{
		'src': '/static/pwa/images/logo160x16.png',
		'media': '(device-width: 320px) and (device-height: 568px) and (-webkit-device-pixel-ratio: 2)'
	}
]
PWA_APP_DIR = 'rtl'
PWA_APP_LANG = 'fa-IR'

# TWA / Play Store — Digital Asset Links (.well-known/assetlinks.json)
# بعد از ساخت اپ با Bubblewrap یا PWABuilder، package_name و SHA-256 keystore را اینجا بگذار.
# مثال env: TWA_ANDROID_PACKAGE_NAME=ir.sdo.app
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
    'notion': {
        'language': 'fa',
        'toolbar': [
            'undo', 'redo', '|',
            'heading', '|',
            'fontfamily', 'fontsize', 'fontColor', 'fontBackgroundColor', '|',
            'bold', 'italic', 'underline', 'strikethrough', 'subscript', 'superscript', 'code', '|',
            'alignment', '|',
            'link', 'uploadImage', 'insertTable', 'blockQuote', 'codeBlock', '|',
            'bulletedList', 'numberedList', 'todoList', 'outdent', 'indent', '|',
            'horizontalLine', 'specialCharacters', '|',
            'removeFormat', 'sourceEditing'
        ],
        'fontFamily': {
            'options': [
                'default',
                'Arial, Helvetica, sans-serif',
                'Courier New, Courier, monospace',
                'Georgia, serif',
                'Lucida Sans Unicode, Lucida Grande, sans-serif',
                'Tahoma, Geneva, sans-serif',
                'Times New Roman, Times, serif',
                'Trebuchet MS, Helvetica, sans-serif',
                'Verdana, Geneva, sans-serif',
                'B Nazanin',
                'B Titr',
                'B Yekan',
                'B Zar',
                'Iranian Sans',
                'Tahoma'
            ]
        },
        'fontSize': {
            'options': [
                9, 11, 13, 'default', 17, 19, 21, 24, 28, 32, 36, 48, 60, 72
            ]
        },
        'heading': {
            'options': [
                { 'model': 'paragraph', 'title': 'پاراگراف', 'class': 'ck-heading_paragraph' },
                { 'model': 'heading1', 'view': 'h1', 'title': 'سرتیتر 1', 'class': 'ck-heading_heading1' },
                { 'model': 'heading2', 'view': 'h2', 'title': 'سرتیتر 2', 'class': 'ck-heading_heading2' },
                { 'model': 'heading3', 'view': 'h3', 'title': 'سرتیتر 3', 'class': 'ck-heading_heading3' },
                { 'model': 'heading4', 'view': 'h4', 'title': 'سرتیتر 4', 'class': 'ck-heading_heading4' },
                { 'model': 'heading5', 'view': 'h5', 'title': 'سرتیتر 5', 'class': 'ck-heading_heading5' },
                { 'model': 'heading6', 'view': 'h6', 'title': 'سرتیتر 6', 'class': 'ck-heading_heading6' }
            ]
        },
        'table': {
            'contentToolbar': [
                'tableColumn', 'tableRow', 'mergeTableCells',
                'tableProperties', 'tableCellProperties'
            ],
            'tableProperties': {
                'borderColors': customColorPalette,
                'backgroundColors': customColorPalette
            },
            'tableCellProperties': {
                'borderColors': customColorPalette,
                'backgroundColors': customColorPalette
            }
        },
        'image': {
            'toolbar': [
                'imageTextAlternative', '|',
                'imageStyle:alignLeft', 'imageStyle:alignRight', 'imageStyle:alignCenter', 'imageStyle:side', '|'
            ],
            'styles': [
                'full',
                'side',
                'alignLeft',
                'alignRight',
                'alignCenter'
            ]
        },
        'link': {
            'decorators': {
                'openInNewTab': {
                    'mode': 'manual',
                    'label': 'باز کردن در تب جدید',
                    'attributes': {
                        'target': '_blank',
                        'rel': 'noopener noreferrer'
                    }
                }
            }
        }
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
SESSION_COOKIE_SECURE = True  # Only send cookie over HTTPS
SESSION_COOKIE_HTTPONLY = True  # Prevent JavaScript access to session cookie
SESSION_COOKIE_SAMESITE = 'Lax'  # Protect against CSRF


SESSION_COOKIE_NAME = 'sdo_sessionid'
CSRF_COOKIE_NAME = 'sdo_csrftoken'




BOT_TOKEN = "1659948040:OuQr882mdgovZRzsmMsQLtbAAXc7c3RGBJI"
