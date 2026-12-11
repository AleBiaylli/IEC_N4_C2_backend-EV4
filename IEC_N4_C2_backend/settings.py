"""
Django settings for IEC_N4_C2_backend project (BuildCorp - EV4).

La configuración de entorno se carga desde variables de entorno y, en
desarrollo, desde un archivo `.env` no versionado. Ningún secreto real
(contraseña de PostgreSQL, SECRET_KEY, credenciales AWS) queda escrito en
este archivo: eso permite reproducir el despliegue sin filtrar credenciales
en el repositorio.

Variables principales:
    DJANGO_SECRET_KEY, DJANGO_DEBUG, DJANGO_ALLOWED_HOSTS,
    DJANGO_CSRF_TRUSTED_ORIGINS, DB_*, AWS_*, USE_S3.
"""

import os
from datetime import timedelta
from pathlib import Path

from django.core.exceptions import ImproperlyConfigured

# Build paths inside the project like this: BASE_DIR / 'subdir'.
BASE_DIR = Path(__file__).resolve().parent.parent


# ==============================================================================
# CARGA DE VARIABLES DE ENTORNO
# ==============================================================================

def _load_dotenv():
    """Carga `.env` si python-dotenv está disponible (desarrollo local)."""
    try:
        from dotenv import load_dotenv
    except ImportError:  # pragma: no cover - dependencia declarada en requirements.
        return
    load_dotenv(BASE_DIR / ".env")


_load_dotenv()


def env_bool(name, default=False):
    """Lee un booleano desde el entorno aceptando valores habituales."""
    raw = os.environ.get(name)
    if raw is None:
        return default
    return raw.strip().lower() in {"1", "true", "yes", "on", "si", "sí"}


def env_int(name, default):
    """Lee un entero desde el entorno con un valor por defecto seguro."""
    raw = os.environ.get(name)
    if raw is None or raw.strip() == "":
        return default
    try:
        return int(raw)
    except ValueError as exc:
        raise ImproperlyConfigured(f"{name} debe ser un número entero.") from exc


def env_list(name, default=None):
    """Lee una lista separada por comas desde el entorno."""
    raw = os.environ.get(name)
    if raw is None:
        return list(default or [])
    return [item.strip() for item in raw.split(",") if item.strip()]


# ==============================================================================
# SEGURIDAD BÁSICA
# ==============================================================================

DEBUG = env_bool("DJANGO_DEBUG", False)

SECRET_KEY = os.environ.get("DJANGO_SECRET_KEY")
if not SECRET_KEY:
    if DEBUG:
        # Clave efímera solo para desarrollo local. No se usa en producción.
        SECRET_KEY = "dev-only-insecure-key-change-me"
    else:
        raise ImproperlyConfigured(
            "Define DJANGO_SECRET_KEY en el entorno (o en .env) antes de "
            "ejecutar con DJANGO_DEBUG=False."
        )

ALLOWED_HOSTS = env_list(
    "DJANGO_ALLOWED_HOSTS",
    ["localhost", "127.0.0.1", "[::1]"] if DEBUG else [],
)
if not DEBUG and not ALLOWED_HOSTS:
    raise ImproperlyConfigured(
        "Define DJANGO_ALLOWED_HOSTS con los dominios o IP del servidor."
    )

CSRF_TRUSTED_ORIGINS = env_list("DJANGO_CSRF_TRUSTED_ORIGINS")
CSRF_FAILURE_VIEW = "django.views.csrf.csrf_failure"

# Cabeceras y cookies seguras. Los flags Secure solo se activan cuando la
# aplicación se sirve por HTTPS (por ejemplo detrás de Nginx/API Gateway).
SECURE_CONTENT_TYPE_NOSNIFF = True
SECURE_REFERRER_POLICY = "same-origin"
X_FRAME_OPTIONS = "DENY"
SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = "Lax"
CSRF_COOKIE_SAMESITE = "Lax"
SESSION_COOKIE_AGE = env_int("DJANGO_SESSION_COOKIE_AGE", 60 * 60 * 8)

if env_bool("DJANGO_BEHIND_PROXY", not DEBUG):
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")

if not DEBUG:
    SECURE_SSL_REDIRECT = env_bool("DJANGO_SECURE_SSL_REDIRECT", True)
    SESSION_COOKIE_SECURE = env_bool("DJANGO_SESSION_COOKIE_SECURE", True)
    CSRF_COOKIE_SECURE = env_bool("DJANGO_CSRF_COOKIE_SECURE", True)
    SECURE_HSTS_SECONDS = env_int("DJANGO_SECURE_HSTS_SECONDS", 3600)
    SECURE_HSTS_INCLUDE_SUBDOMAINS = env_bool(
        "DJANGO_SECURE_HSTS_INCLUDE_SUBDOMAINS", True
    )
    SECURE_HSTS_PRELOAD = env_bool("DJANGO_SECURE_HSTS_PRELOAD", True)


# ==============================================================================
# APLICACIONES Y MIDDLEWARE
# ==============================================================================

INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'drf_spectacular',
    'rest_framework',
    'rest_framework_simplejwt',
    'storages',
    'api',
]

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    # WhiteNoise sirve los estáticos compilados en EC2 cuando no se usa S3.
    'whitenoise.middleware.WhiteNoiseMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

ROOT_URLCONF = 'IEC_N4_C2_backend.urls'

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
            ],
        },
    },
]

WSGI_APPLICATION = 'IEC_N4_C2_backend.wsgi.application'


# ==============================================================================
# BASE DE DATOS (RDS PostgreSQL en producción)
# ==============================================================================

AUTH_USER_MODEL = 'api.CustomUser'

DB_ENGINE = os.environ.get("DB_ENGINE", "django.db.backends.postgresql")

if DB_ENGINE == "django.db.backends.sqlite3":
    # Alternativa solo para pruebas automatizadas o ejecución sin PostgreSQL.
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.sqlite3",
            "NAME": BASE_DIR / os.environ.get("DB_NAME", "db.sqlite3"),
        }
    }
else:
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.postgresql",
            "NAME": os.environ.get("DB_NAME", "bd_buildcorp"),
            "USER": os.environ.get("DB_USER", "buildcorp_app"),
            "PASSWORD": os.environ.get("DB_PASSWORD", ""),
            "HOST": os.environ.get("DB_HOST", "127.0.0.1"),
            "PORT": os.environ.get("DB_PORT", "5432"),
            "CONN_MAX_AGE": env_int("DB_CONN_MAX_AGE", 60),
            "OPTIONS": {
                # `require` obliga a cifrar el tráfico hacia RDS. En local se
                # puede usar `prefer` o `disable`.
                "sslmode": os.environ.get("DB_SSLMODE", "prefer"),
                "connect_timeout": env_int("DB_CONNECT_TIMEOUT", 10),
            },
        }
    }


# ==============================================================================
# CONTRASEÑAS
# ==============================================================================

AUTH_PASSWORD_VALIDATORS = [
    {
        'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator',
        'OPTIONS': {'min_length': 10},
    },
    {
        'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator',
    },
]

# PBKDF2-SHA256 es el hasher por defecto de Django. Se declara de forma
# explícita para evidenciar la configuración de EV4 y se deja la puerta
# abierta a Argon2 instalando `argon2-cffi` y agregando su hasher al inicio.
PASSWORD_HASHERS = [
    'django.contrib.auth.hashers.PBKDF2PasswordHasher',
    'django.contrib.auth.hashers.PBKDF2SHA1PasswordHasher',
    'django.contrib.auth.hashers.Argon2PasswordHasher',
    'django.contrib.auth.hashers.BCryptSHA256PasswordHasher',
    'django.contrib.auth.hashers.ScryptPasswordHasher',
]


# ==============================================================================
# INTERNACIONALIZACIÓN
# ==============================================================================

LANGUAGE_CODE = 'es'

TIME_ZONE = 'America/Santiago'

USE_I18N = True

USE_TZ = True


# ==============================================================================
# ARCHIVOS ESTÁTICOS Y MULTIMEDIA (S3 OPCIONAL)
# ==============================================================================

STATIC_URL = os.environ.get("STATIC_URL", "/static/")
STATIC_ROOT = BASE_DIR / 'staticfiles'
STATICFILES_DIRS = [BASE_DIR / 'static']

MEDIA_URL = os.environ.get("MEDIA_URL", "/media/")
MEDIA_ROOT = BASE_DIR / 'media'

USE_S3 = env_bool("USE_S3", False)
AWS_STORAGE_BUCKET_NAME = os.environ.get("AWS_STORAGE_BUCKET_NAME", "")
AWS_S3_REGION_NAME = os.environ.get("AWS_S3_REGION_NAME", "us-east-1")
AWS_S3_CUSTOM_DOMAIN = os.environ.get("AWS_S3_CUSTOM_DOMAIN", "")
AWS_QUERYSTRING_AUTH = env_bool("AWS_QUERYSTRING_AUTH", not bool(AWS_S3_CUSTOM_DOMAIN))
AWS_S3_FILE_OVERWRITE = False
AWS_DEFAULT_ACL = None  # El bucket permanece privado (Block Public Access).
AWS_S3_OBJECT_PARAMETERS = {
    "CacheControl": os.environ.get("AWS_S3_CACHE_CONTROL", "max-age=86400"),
}
AWS_S3_SIGNATURE_VERSION = "s3v4"
AWS_S3_VERIFY = True

STORAGES = {
    "default": {
        "BACKEND": "django.core.files.storage.FileSystemStorage",
    },
    "staticfiles": {
        "BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage",
    },
}

if USE_S3:
    if not AWS_STORAGE_BUCKET_NAME:
        raise ImproperlyConfigured(
            "USE_S3=True requiere AWS_STORAGE_BUCKET_NAME."
        )
    _s3_options = {
        "bucket_name": AWS_STORAGE_BUCKET_NAME,
        "region_name": AWS_S3_REGION_NAME,
        "default_acl": None,
        "file_overwrite": False,
        "querystring_auth": AWS_QUERYSTRING_AUTH,
        "object_parameters": AWS_S3_OBJECT_PARAMETERS,
        "signature_version": AWS_S3_SIGNATURE_VERSION,
    }
    if AWS_S3_CUSTOM_DOMAIN:
        _s3_options["custom_domain"] = AWS_S3_CUSTOM_DOMAIN

    STORAGES["default"] = {
        "BACKEND": "storages.backends.s3.S3Storage",
        "OPTIONS": dict(_s3_options),
    }
    STORAGES["staticfiles"] = {
        "BACKEND": "storages.backends.s3.S3StaticStorage",
        "OPTIONS": dict(_s3_options),
    }
    if AWS_S3_CUSTOM_DOMAIN:
        STATIC_URL = f"https://{AWS_S3_CUSTOM_DOMAIN}/static/"
        MEDIA_URL = f"https://{AWS_S3_CUSTOM_DOMAIN}/media/"

# WhiteNoise comprime los estáticos servidos desde EC2 (sin manifest para no
# romper referencias si cambia el hash entre despliegues).
WHITENOISE_KEEP_ONLY_HASHED_FILES = False
WHITENOISE_MAX_AGE = env_int("WHITENOISE_MAX_AGE", 60 * 60 * 24 * 30)


# ==============================================================================
# CORREO (LOG A CONSOLA POR DEFECTO; CONFIGURABLE POR ENTORNO)
# ==============================================================================

MAILERS = {
    'default': {
        'BACKEND': os.environ.get(
            "EMAIL_BACKEND", "django.core.mail.backends.console.EmailBackend"
        ),
    },
}


# ==============================================================================
# DJANGO REST FRAMEWORK / JWT / OPENAPI
# ==============================================================================

REST_FRAMEWORK = {
    'DEFAULT_SCHEMA_CLASS': 'drf_spectacular.openapi.AutoSchema',
    'DEFAULT_AUTHENTICATION_CLASSES': [
        # JWT primero: evita que una cookie de sesión activa obligue a validar
        # CSRF cuando el cliente envía `Authorization: Bearer ...`.
        'rest_framework_simplejwt.authentication.JWTAuthentication',
        'rest_framework.authentication.SessionAuthentication',
        'rest_framework.authentication.BasicAuthentication',
    ],
    'DEFAULT_PERMISSION_CLASSES': [
        'rest_framework.permissions.IsAuthenticatedOrReadOnly',
    ],
    'DEFAULT_PAGINATION_CLASS': 'rest_framework.pagination.PageNumberPagination',
    'PAGE_SIZE': env_int("DRF_PAGE_SIZE", 50),
    # Defensa en profundidad: API Gateway aplica el throttling exigido por
    # EV4; estos límites protegen además si se accede directo a la EC2.
    'DEFAULT_THROTTLE_CLASSES': [
        'rest_framework.throttling.AnonRateThrottle',
        'rest_framework.throttling.UserRateThrottle',
    ],
    'DEFAULT_THROTTLE_RATES': {
        'anon': os.environ.get("DRF_THROTTLE_ANON", "60/min"),
        'user': os.environ.get("DRF_THROTTLE_USER", "600/min"),
    },
}

SPECTACULAR_SETTINGS = {
    'TITLE': 'BuildCorp API - Control y Alquiler de Herramientas',
    'DESCRIPTION': (
        'API REST para gestión de flota de construcción, alquileres y control '
        'de morosidad. Autenticación JWT, autorización RBAC y persistencia en '
        'PostgreSQL (Amazon RDS en producción).'
    ),
    'VERSION': '1.0.0',
    'SERVE_INCLUDE_SCHEMA': False,
    # Evita que vistas web no pertenecientes a REST tumben el generador
    'SCHEMA_COERCE_PATH_PK_SUFFIX': True,
}

SIMPLE_JWT = {
    'ACCESS_TOKEN_LIFETIME': timedelta(
        minutes=env_int("JWT_ACCESS_MINUTES", 60)
    ),
    'REFRESH_TOKEN_LIFETIME': timedelta(days=env_int("JWT_REFRESH_DAYS", 1)),
    'AUTH_HEADER_TYPES': ('Bearer',),
    'UPDATE_LAST_LOGIN': True,
}


# ==============================================================================
# LOGGING (CloudWatch Agent recolecta stdout/journal en producción)
# ==============================================================================

LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {
        "verbose": {
            "format": "{levelname} {asctime} {name} {process:d} {thread:d} {message}",
            "style": "{",
        },
    },
    "handlers": {
        "console": {
            "class": "logging.StreamHandler",
            "formatter": "verbose",
        },
    },
    "root": {
        "handlers": ["console"],
        "level": os.environ.get("DJANGO_LOG_LEVEL", "INFO"),
    },
}


# ==============================================================================
# REDIRECCIÓN DE AUTENTICACIÓN
# ==============================================================================

LOGIN_URL = '/login/'
LOGIN_REDIRECT_URL = '/'
LOGOUT_REDIRECT_URL = '/'
