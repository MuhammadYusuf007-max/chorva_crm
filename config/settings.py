import os
from pathlib import Path

# Build paths inside the project like this: BASE_DIR / 'subdir'.
BASE_DIR = Path(__file__).resolve().parent.parent


# Quick-start development settings - unsuitable for production
# See https://docs.djangoproject.com/en/6.0/howto/deployment/checklist/

# SECURITY WARNING: keep the secret key used in production secret!
SECRET_KEY = 'django-insecure-4h&fqu25q3xb82w40l!4t96fp8btc%=n6mpr5h64!p35#69^60'

# SECURITY WARNING: don't run with debug turned on in production!
DEBUG = True

ALLOWED_HOSTS = []


# Application definition

INSTALLED_APPS = [
    'jazzmin',
    'import_export',
    'django.contrib.humanize',
    'farm.apps.FarmConfig',
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
]

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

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
                'django.template.context_processors.media',
            ],
        },
    },
]
WSGI_APPLICATION = 'config.wsgi.application'


# Database
# https://docs.djangoproject.com/en/6.0/ref/settings/#databases

DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.sqlite3',
        'NAME': BASE_DIR / 'db.sqlite3',
    }
}


# Password validation
# https://docs.djangoproject.com/en/6.0/ref/settings/#auth-password-validators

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
# https://docs.djangoproject.com/en/6.0/topics/i18n/

LANGUAGE_CODE = 'uz'

TIME_ZONE = 'Asia/Tashkent'

USE_I18N = True

USE_TZ = True


# Static files (CSS, JavaScript, Images)
# https://docs.djangoproject.com/en/6.0/howto/static-files/

STATIC_URL = 'static/'
STATICFILES_DIRS = [BASE_DIR / 'farm' / 'static']

MEDIA_URL = 'media/'
MEDIA_ROOT = BASE_DIR / 'media'

# --- JAZZMIN ADMIN PANEL SOZLAMALARI ---
JAZZMIN_SETTINGS = {
    "site_title": "Chorva CRM",
    "site_header": "Chorva Boshqaruvi",
    "site_brand": "Chorva CRM",
    "welcome_sign": "Ferma boshqaruv tizimiga xush kelibsiz!",
    "copyright": "Chorvachilik CRM",

    "search_model": ["farm.Cattle", "farm.Worker"],

    "topmenu_links": [
        {"name": "Dashboard", "url": "/", "new_window": False, "icon": "fas fa-chart-line"},
        {"name": "Buqalar", "url": "admin:farm_cattle_changelist", "icon": "fas fa-cow"},
        {"name": "Excel", "url": "/export/excel/", "icon": "fas fa-file-excel"},
    ],

    "usermenu_links": [
        {"name": "Bosh sahifa", "url": "/", "icon": "fas fa-home"},
    ],

    "show_sidebar": True,
    "navigation_expanded": True,
    "hide_apps": [],
    "hide_models": ["auth.Group"],

    "order_with_respect_to": [
        "farm",
        "farm.Worker",
        "farm.FeedType",
        "farm.FeedInventory",
        "farm.ExtraExpense",
        "farm.Cattle",
        "farm.MonthlyOverhead",
        "farm.MonthlyDistribution",
        "auth",
    ],

    "custom_links": {
        "farm": [
            {
                "name": "Umumiy Dashboard",
                "url": "/",
                "icon": "fas fa-tachometer-alt",
                "permissions": ["farm.view_cattle"],
            },
        ],
    },

    "icons": {
        "auth": "fas fa-users-cog",
        "auth.user": "fas fa-user-shield",
        "auth.Group": "fas fa-users",
        "farm": "fas fa-tractor",
        "farm.Cattle": "fas fa-cow",
        "farm.Worker": "fas fa-user-tie",
        "farm.FeedInventory": "fas fa-warehouse",
        "farm.FeedType": "fas fa-wheat-awn",
        "farm.ExtraExpense": "fas fa-receipt",
        "farm.MonthlyOverhead": "fas fa-bolt",
        "farm.MonthlyDistribution": "fas fa-history",
    },

    "default_icon_parents": "fas fa-folder",
    "default_icon_children": "fas fa-circle",

    "related_modal_active": True,
    "custom_css": "farm/css/admin_custom.css",
    "show_ui_builder": False,
    "changeform_format": "horizontal_tabs",
    "changeform_format_overrides": {
        "farm.cattle": "collapsible",
    },
}

JAZZMIN_UI_TWEAKS = {
    "theme": "flatly",
    "dark_mode_theme": "darkly",
    "navbar": "navbar-dark navbar-primary",
    "sidebar": "sidebar-dark-primary",
    "accent": "accent-teal",
    "navbar_fixed": True,
    "sidebar_fixed": True,
    "sidebar_nav_compact_style": False,
    "sidebar_nav_child_indent": True,
    "footer_fixed": False,
    "body_small_text": False,
    "brand_colour": "navbar-primary",
}