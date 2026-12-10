# settings
from pathlib import Path
from django.core.exceptions import ImproperlyConfigured
from dotenv import load_dotenv
import os
import dj_database_url
from email.utils import formataddr
from corsheaders.defaults import default_headers



BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env.local")

# SECURITY WARNING: don't run with debug turned on in production!
DEBUG = os.getenv("DEBUG", "False").lower() in {"true", "1"}

BACKEND_DOMAIN      = os.getenv("BACKEND_DOMAIN", "localhost:8000")
FRONTEND_BASE_URL   = os.getenv("FRONTEND_BASE_URL", "http://localhost:5173").rstrip("/")

CLOUDINARY_STORAGE = {
    "CLOUD_NAME": os.getenv("CLOUDINARY_CLOUD_NAME"),
    "API_KEY":    os.getenv("CLOUDINARY_API_KEY"),
    "API_SECRET": os.getenv("CLOUDINARY_API_SECRET"),
    "MEDIA_ROOT": "media",
}


# ───────── Heroku など DATABASE_URL が定義されている環境では Postgres ─────────


DATABASES = {
  "default": dj_database_url.config(
    default=os.environ.get("DATABASE_URL", "sqlite:///db.sqlite3"),
    conn_max_age=600,
    ssl_require=bool(os.environ.get("DATABASE_SSL_REQUIRE", "")),
  )
}

# If DATABASE_URL is set (e.g. on Heroku/Render), override with Postgres
if os.getenv("DATABASE_URL"):
    ssl_require = os.getenv("DATABASE_SSL_REQUIRE", "True" if not DEBUG else "False") == "True"
    DATABASES["default"] = dj_database_url.config(conn_max_age=600, ssl_require=ssl_require)


STORAGES = {
    "default": {"BACKEND": "cloudinary_storage.storage.MediaCloudinaryStorage"},
    "staticfiles": {"BACKEND": "whitenoise.storage.CompressedManifestStaticFilesStorage"},
}

MEDIA_ROOT = os.path.join(BASE_DIR, 'media')  
MEDIA_URL = '/media/'
STATIC_ROOT = BASE_DIR / 'staticfiles'

# SECURITY WARNING: keep the secret key used in production secret!
SECRET_KEY = os.getenv("DJANGO_SECRET_KEY")
if not SECRET_KEY:
    if not DEBUG:
        raise ImproperlyConfigured("DJANGO_SECRET_KEY is required when DEBUG is disabled.")
    SECRET_KEY = "insecure-dev-key"

ACCOUNT_DEFAULT_HTTP_PROTOCOL = os.getenv("ACCOUNT_PROTOCOL", "http" if DEBUG else "https")

_extra_hosts = [h.strip() for h in os.getenv("EXTRA_ALLOWED_HOSTS", "").split(",") if h.strip()]
ALLOWED_HOSTS = [BACKEND_DOMAIN, *_extra_hosts]
if DEBUG:
    for _dev_host in ("127.0.0.1", "localhost"):
        if _dev_host not in ALLOWED_HOSTS:
            ALLOWED_HOSTS.append(_dev_host)

# ACCOUNT_ADAPTER = 'core.adapters.MyAccountAdapter'    # ★allauthアダプタ有効化

# Application definition

INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'django.contrib.sites',
    'django_filters',
    'django_bootstrap5',
    'django_bootstrap_icons',
    'allauth',
    'allauth.account',
    'allauth.socialaccount',
    'django_contact_form',
    'widget_tweaks',
    'rest_framework.authtoken',
    'corsheaders',
    'rest_framework',
    'dj_rest_auth',
    
    'import_export', 
    "cloudinary",
    "cloudinary_storage",
    'post_office',
    
    'accounts.apps.AccountsConfig',
    'core.apps.CoreConfig',
    'payments.apps.PaymentsConfig',
    'notifications',
]

MIDDLEWARE = [
    'corsheaders.middleware.CorsMiddleware', 
    'django.middleware.security.SecurityMiddleware',
    'whitenoise.middleware.WhiteNoiseMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
    "allauth.account.middleware.AccountMiddleware",
    'core.middleware.CurrentUserMiddleware',
]

if DEBUG:
    INSTALLED_APPS.append("django_browser_reload")
    MIDDLEWARE.append("django_browser_reload.middleware.BrowserReloadMiddleware")

# django-cloudinary-storage 0.3.0 の collectstatic が settings.STATICFILES_STORAGE を
# 直接参照するため、STORAGES["staticfiles"] と併せて互換維持する。
STATICFILES_STORAGE = 'whitenoise.storage.CompressedManifestStaticFilesStorage'

ROOT_URLCONF = 'config.urls'

SITE_ID = 1

REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": (
        "rest_framework.authentication.TokenAuthentication",
        # "rest_framework.authentication.SessionAuthentication",
    ),
    "DEFAULT_PERMISSION_CLASSES": ("rest_framework.permissions.IsAuthenticated",),
    "DEFAULT_PAGINATION_CLASS": "rest_framework.pagination.PageNumberPagination",
    "PAGE_SIZE": 20,
    "DEFAULT_THROTTLE_CLASSES": [
        "rest_framework.throttling.AnonRateThrottle",
        "rest_framework.throttling.UserRateThrottle",
        "rest_framework.throttling.ScopedRateThrottle",
    ],
    "DEFAULT_THROTTLE_RATES": {
        "anon":    "30/minute",
        "user":    "120/minute",
        "contact": "5/hour",
        "like":    "60/minute",
        "block":   "30/minute",
        "report":  "20/hour",
        "message": "30/minute",
        "upload":  "20/hour",
        "checkout": "10/hour",
        "dj_rest_auth": "20/minute",
        "dj_rest_auth_password_reset": "5/hour",
        "dj_rest_auth_register": "10/hour",
    },
    "NUM_PROXIES": int(os.getenv("DRF_NUM_PROXIES", "1")),
}

REST_AUTH = {
    "SESSION_LOGIN": False,
    "PASSWORD_RESET_CONFIRM_SERIALIZER": "core.api_serializers.TokenRevokingPasswordResetConfirmSerializer",
    "PASSWORD_CHANGE_SERIALIZER": "core.api_serializers.TokenRevokingPasswordChangeSerializer",
}


AUTH_USER_MODEL = 'accounts.User'

_extra_cors = [o.strip().rstrip("/") for o in os.getenv("EXTRA_CORS_ORIGINS", "").split(",") if o.strip()]
_capacitor_origins = ["capacitor://localhost", "https://localhost", "http://localhost"]
CORS_ALLOWED_ORIGINS = [FRONTEND_BASE_URL, *_capacitor_origins, *_extra_cors]
if DEBUG:
    for _dev_origin in ("http://localhost:5173", "http://127.0.0.1:5173"):
        if _dev_origin not in CORS_ALLOWED_ORIGINS:
            CORS_ALLOWED_ORIGINS.append(_dev_origin)
CORS_ALLOW_CREDENTIALS = False

# 念のため明示（プリフライトでAuthorization等を許可）
CORS_ALLOW_HEADERS = list(default_headers) + [
    "authorization", "x-csrftoken", "x-requested-with", "x-silent",
]

CSRF_TRUSTED_ORIGINS = [
    f"{'http' if DEBUG else 'https'}://{BACKEND_DOMAIN}",
    FRONTEND_BASE_URL,
    *_extra_cors,
]
if DEBUG:
    for _dev_origin in ("http://localhost:5173", "http://127.0.0.1:5173"):
        if _dev_origin not in CSRF_TRUSTED_ORIGINS:
            CSRF_TRUSTED_ORIGINS.append(_dev_origin)


TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [BASE_DIR / 'templates'],  # ★これでプロジェクト直下の templates を参照
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.debug',
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
            ],
        },
    },
]

TEMPLATES[0]["OPTIONS"]["context_processors"] += [
    "core.context_processors.matched_set",
]

WSGI_APPLICATION = 'config.wsgi.application'


# Database
# https://docs.djangoproject.com/en/5.1/ref/settings/#databases


# Password validation
# https://docs.djangoproject.com/en/5.1/ref/settings/#auth-password-validators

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


# Internationalization
# https://docs.djangoproject.com/en/5.1/topics/i18n/

LANGUAGE_CODE = 'ja'
TIME_ZONE = 'Asia/Tokyo'
USE_I18N = True
USE_TZ = True


# Static files (CSS, JavaScript, Images)
# https://docs.djangoproject.com/en/5.1/howto/static-files/

STATIC_URL = '/static/'
STATICFILES_DIRS = [
    BASE_DIR / 'static',  # 例
]

# Default primary key field type
# https://docs.djangoproject.com/en/5.1/ref/settings/#default-auto-field

DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'




# ---------- メール設定 ----------
EMAIL_BACKEND = os.getenv(
	"DJANGO_EMAIL_BACKEND",          # ← 環境変数があればそれを優先
	"post_office.EmailBackend"       # ← ない場合は post_office を使う
)

EMAIL_HOST = os.getenv("DJANGO_EMAIL_HOST", "")
EMAIL_PORT = int(os.getenv("DJANGO_EMAIL_PORT", "587"))
EMAIL_HOST_USER = os.getenv("DJANGO_EMAIL_HOST_USER", "")
EMAIL_HOST_PASSWORD = os.getenv("DJANGO_EMAIL_HOST_PASSWORD", "")
EMAIL_USE_TLS = os.getenv("DJANGO_EMAIL_USE_TLS", "True") == "True"
EMAIL_USE_SSL = os.getenv("DJANGO_EMAIL_USE_SSL", "False") == "True"

RAW_FROM_EMAIL = os.getenv("DJANGO_DEFAULT_FROM_EMAIL", "webmaster@localhost")
DEFAULT_FROM_EMAIL = formataddr(("EXMATCH", RAW_FROM_EMAIL))

CONTACT_EMAIL = os.getenv("CONTACT_EMAIL", "support@exmatch.jp")

# == 認証周り ==
AUTHENTICATION_BACKENDS = [
    "django.contrib.auth.backends.ModelBackend",
    "allauth.account.auth_backends.AuthenticationBackend",
]

ACCOUNT_LOGIN_METHODS = {"email", "username"}  # セットで指定
ACCOUNT_SIGNUP_FIELDS = ["email*", "username*", "password1*", "password2*"]


# --- Sign-Up / 認証設定 -------------------------------
LOGIN_REDIRECT_URL = "/mypage/"
ACCOUNT_LOGOUT_ON_GET = False

ACCOUNT_EMAIL_SUBJECT_PREFIX = "" 

ACCOUNT_EMAIL_VERIFICATION     = "optional"

ACCOUNT_LOGIN_ON_EMAIL_CONFIRMATION        = True
ACCOUNT_EMAIL_CONFIRMATION_USER_ACTIVATION = True

ACCOUNT_FORMS = { "signup": "core.forms.CustomSignupForm" }

ACCOUNT_CONFIRM_EMAIL_ON_GET = True                        # クリックだけで確定

ACCOUNT_EMAIL_CONFIRMATION_ANONYMOUS_REDIRECT_URL     = f"{FRONTEND_BASE_URL}/login?verified=1"
ACCOUNT_EMAIL_CONFIRMATION_AUTHENTICATED_REDIRECT_URL = f"{FRONTEND_BASE_URL}/login?verified=1"


# --- STRIPE -------------------------------

STRIPE_PUBLIC_KEY = os.getenv("STRIPE_PUBLIC_KEY")
STRIPE_SECRET_KEY = os.getenv("STRIPE_SECRET_KEY")
STRIPE_ENDPOINT_SECRET = os.getenv("STRIPE_ENDPOINT_SECRET")

# Production Price IDs are account-specific. Sandbox IDs stay in payments.views.
STRIPE_PRICE_IDS = {
    key.removeprefix("STRIPE_PRICE_").lower(): value.strip()
    for key, value in os.environ.items()
    if key.startswith("STRIPE_PRICE_") and value.strip()
}

# --- キャンペーン設定 -------------------------------

CAMPAIGN_BONUS_ACTIVE = os.getenv("CAMPAIGN_BONUS_ACTIVE", "true").lower() == "true"
OPTION_DISCOUNT_ACTIVE = os.getenv("OPTION_DISCOUNT_ACTIVE", "true").lower() == "true"

# --- 通報 -------------------------------
REPORT_REASONS = [
	("abuse",   "暴言・ハラスメント"),
	("spam",    "スパム行為"),
	("scam",    "詐欺・金銭要求"),
	("harass",  "ストーカー・しつこい連絡"),
	("illegal", "違法・不適切コンテンツ"),
]


# --- セキュリティヘッダー (本番向け) -------------------------------
if not DEBUG:
    SECURE_HSTS_SECONDS = 31536000          # 1年
    SECURE_HSTS_INCLUDE_SUBDOMAINS = True
    SECURE_HSTS_PRELOAD = True
    SECURE_SSL_REDIRECT = True
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True

SECURE_CONTENT_TYPE_NOSNIFF = True          # X-Content-Type-Options: nosniff
SECURE_REFERRER_POLICY = "strict-origin-when-cross-origin"
X_FRAME_OPTIONS = "DENY"


# --- settings.py (末尾あたり) ---
NG_WORDS = [
    # 罵倒・蔑称
    "ばか", "バカ", "馬鹿", "アホ", "あほ", "死ね", "しね",
    "クズ", "くず", "ゴミ", "ごみ", "キモい", "きもい",
    "消えろ", "カス", "かす", "ブス", "ぶす", "デブ", "でぶ",
    # 差別・ヘイト
    "障害者", "池沼", "チョン", "在日", "死刑", "殺す",
    # 性的ハラスメント
    "やらせろ", "裸送って", "エロい", "まんこ", "ちんこ",
    # 伏字・変形例
    "ｼﾈ", "氏ね", "ﾀﾋね",
]