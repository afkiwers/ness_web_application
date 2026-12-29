import os
import environ
from pathlib import Path

# Build paths inside the project like this: BASE_DIR / 'subdir'.
BASE_DIR = Path(__file__).resolve().parent.parent

# Load environment variables
env = environ.Env()
environ.Env.read_env(os.path.join(BASE_DIR, '.env'))

# SECURITY WARNING: keep the secret key used in production secret!
SECRET_KEY = env('SECRET_KEY')

# SECURITY WARNING: don't run with debug turned on in production!
DEBUG = env.bool('DEBUG', default=False)

ALLOWED_HOSTS = env.list('ALLOWED_HOSTS')
CSRF_TRUSTED_ORIGINS = env.list('CSRF_TRUSTED_ORIGINS')

# Application definition

INSTALLED_APPS = [
    'daphne',
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'channels',
    'crispy_forms',
    'crispy_bootstrap5',
    'axes',
    'ness_comms',
    'users',
    'error_page',
    'rest_framework',
    'rest_framework_api_key',
]

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'whitenoise.middleware.WhiteNoiseMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    # Must come after SessionMiddleware and before CommonMiddleware — Django's
    # documented required ordering for locale detection.
    'django.middleware.locale.LocaleMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
    'axes.middleware.AxesMiddleware',
    # Gives a friendly page to empty error responses (e.g. a 405 from a wrong
    # HTTP method) that a browser would otherwise show blank. Innermost on
    # purpose, so it sees the response straight out of the view.
    'error_page.errors.ErrorPageMiddleware',
]

# Shown on the friendly error pages (error_page/errors.py).
BRAND_NAME = env('BRAND_NAME', default='Ness')

# Render a friendly page on CSRF failure instead of Django's bare 403.
CSRF_FAILURE_VIEW = 'error_page.errors.csrf_failure'

AUTH_USER_MODEL = 'users.CustomUser'

ROOT_URLCONF = 'NessWebServer.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [os.path.join(BASE_DIR, 'web_resources', 'template')],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.debug',
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
                'ness_comms.context_processors.version_info',
            ],
        },
    },
]

ASGI_APPLICATION = 'NessWebServer.asgi.application'

# Redis — build URL from parts when REDIS_URL is not explicitly set
def _redis_url() -> str:
    explicit = env('REDIS_URL', default='')
    if explicit:
        return explicit
    password = env('REDIS_PASSWORD', default='')
    host     = env('REDIS_HOST',     default='redis')
    port     = env('REDIS_PORT',     default='6379')
    db       = env('REDIS_DB',       default='0')
    auth     = f':{password}@' if password else ''
    return f'redis://{auth}{host}:{port}/{db}'

REDIS_URL = _redis_url()

CHANNEL_LAYERS = {
    'default': {
        'BACKEND': 'channels_redis.core.RedisChannelLayer',
        'CONFIG': {
            'hosts': [REDIS_URL],
        },
    },
}

AUTHENTICATION_BACKENDS = [
    'axes.backends.AxesBackend',
    'django.contrib.auth.backends.ModelBackend',
]

DATABASES = {
    'default': {
        'ENGINE': env('DB_ENGINE'),
        'NAME': env('DB_NAME'),
        'USER': env('DB_USER'),
        'PASSWORD': env('DB_PASSWORD'),
        'HOST': env('DB_HOST'),
        'PORT': env.int('DB_PORT'),
        'OPTIONS': {
            'sql_mode': env('DB_OPTIONS'),
        }
    }
}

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


REST_FRAMEWORK = {
    'DEFAULT_AUTHENTICATION_CLASSES': (
        'rest_framework.authentication.TokenAuthentication',
        'rest_framework.authentication.SessionAuthentication',
    ),
    'DEFAULT_PERMISSION_CLASSES': (),
    'COERCE_DECIMAL_TO_STRING': False,
    'DEFAULT_THROTTLE_CLASSES': [],
    'DEFAULT_THROTTLE_RATES': {},
}

LANGUAGE_CODE = 'en-us'

# Dashboard interface + login page translations only (Settings stays
# English) — see the "Language" selector on the login page.
LANGUAGES = [
    ('en', 'English'),
    ('es', 'Español'),
    ('de', 'Deutsch'),
]
LOCALE_PATHS = [
    os.path.join(BASE_DIR, 'locale'),
]

TIME_ZONE = 'UTC'

USE_I18N = True

USE_L10N = True

USE_TZ = True

DATE_INPUT_FORMATS = ('%d/%m/%Y', '%d/%m/%y', '%d-%m-%Y')

PROJECT_DIR = os.path.join(BASE_DIR)
STATIC_ROOT = os.path.join(PROJECT_DIR, 'static-files')

STATIC_URL = '/static/'
WHITENOISE_USE_FINDERS = True  # Serve from STATICFILES_DIRS without collectstatic

STATICFILES_DIRS = [
    os.path.join(BASE_DIR, 'web_resources', 'static'),
    # error_page has no static files: its error page is self-contained (inline CSS + SVG).
    os.path.join(BASE_DIR, 'ness_comms', 'static'),
]

MEDIA_URL = '/media/'
MEDIA_ROOT = os.path.join(BASE_DIR, 'media-files')

DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

DATA_UPLOAD_MAX_NUMBER_FIELDS = 1000000

LOGIN_REDIRECT_URL = 'home'
LOGOUT_REDIRECT_URL = 'home'
LOGIN_URL = '/accounts/login/'

# Keep sessions alive until explicit logout (don't expire on browser close)
SESSION_EXPIRE_AT_BROWSER_CLOSE = False
SESSION_COOKIE_AGE = 60 * 60 * 24 * 30  # 30 days

AXES_ENABLED = env.bool('AXES_ENABLED', default=True)
AXES_FAILURE_LIMIT = 5
AXES_RESET_ON_SUCCESS = True
AXES_LOCKOUT_PARAMETERS = ["ip_address", ["username", "user_agent"]]
AXES_LOCKOUT_URL = '/locked-out/'
AXES_COOLOFF_TIME = 1

AXES_IPWARE_META_PRECEDENCE_ORDER = [
    'HTTP_X_FORWARDED_FOR',
    'REMOTE_ADDR',
]

CRISPY_ALLOWED_TEMPLATE_PACKS = "bootstrap5"
CRISPY_TEMPLATE_PACK = "bootstrap5"

# ── Notifications ─────────────────────────────────────────────────────────────
# ntfy.sh (or self-hosted ntfy) push notifications
NTFY_SERVER = env('NTFY_SERVER', default='')   # e.g. https://ntfy.sh
NTFY_TOPIC  = env('NTFY_TOPIC',  default='')   # e.g. my-ness-alerts

# Email notifications
EMAIL_HOST          = env('EMAIL_HOST',          default='')
EMAIL_PORT          = env.int('EMAIL_PORT',      default=587)
EMAIL_HOST_USER     = env('EMAIL_HOST_USER',     default='')
EMAIL_HOST_PASSWORD = env('EMAIL_HOST_PASSWORD', default='')
EMAIL_USE_TLS       = env.bool('EMAIL_USE_TLS',  default=True)
DEFAULT_FROM_EMAIL  = env('DEFAULT_FROM_EMAIL',  default='ness@example.com')
NOTIFICATION_EMAIL  = env('NOTIFICATION_EMAIL',  default='')  # recipient address

