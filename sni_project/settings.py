from pathlib import Path
from django.templatetags.static import static


def get_navigation(request):
    """Sidebar dinamis — mendukung peran_tambahan (multi-role)."""
    user = getattr(request, 'user', None)
    if not user or not user.is_authenticated:
        return []

    semua = user.semua_peran()
    BROAD = {'ADMIN', 'VERIFIKATOR', 'PIC_OPERASIONAL', 'MO'}

    # Menu atoms
    M = {
        'dashboard':  {"title": "Dashboard",                    "link": "/dashboard/",                         "icon": "dashboard"},
        'formulir':   {"title": "Daftar Formulir Permohonan",   "link": "/admin/core/formulirpermohonan/",     "icon": "description"},
        'kajiulang':  {"title": "Kaji Ulang Permohonan",        "link": "/admin/core/kajiulangpermohonan/",    "icon": "fact_check"},
        'kecukupan':  {"title": "Audit Kecukupan",               "link": "/audit-kecukupan/",                   "icon": "playlist_add_check"},
        'audit':      {"title": "Audit Lapangan",               "link": "/admin/core/penugasanaudit/",         "icon": "manage_search"},
        'perbaikan':  {"title": "Tindakan Perbaikan",           "link": "/tindakan-perbaikan/",                "icon": "build"},
        'laporan':    {"title": "Laporan Kegiatan",             "link": "/laporan-auditor/",                   "icon": "summarize"},
        'evaluasi':   {"title": "Evaluasi Audit",               "link": "/evaluasi/",                         "icon": "assessment"},
        'amandemen':  {"title": "Amandemen Sertifikat",         "link": "/admin/core/amandemensertifikat/",    "icon": "edit_document"},
        'user':       {"title": "Pengguna",                     "link": "/admin/core/user/",                   "icon": "person"},
        'kompetensi': {"title": "Kompetensi Auditor",           "link": "/admin/core/kompetensiauditor/",      "icon": "military_tech"},
        'sftp':       {"title": "Setting SFTP",                 "link": "/admin/core/konfigurasisftp/",        "icon": "settings_ethernet"},
        'notif':      {"title": "Setting Notifikasi",           "link": "/admin/core/konfigurasiwagateway/",   "icon": "chat"},
    }

    SETTING_ITEMS = [M['user'], M['kompetensi'], M['sftp'], M['notif']]
    PERMOHONAN_ITEMS = [M['dashboard'], M['formulir'], M['kajiulang'], M['kecukupan'], M['audit'],
                        M['perbaikan'], M['evaluasi'], M['amandemen']]

    # ── Role BROAD (admin, MO, PIC, verifikator) → tampilkan semua ────────────
    if semua & BROAD:
        nav = [{"title": "Permohonan", "items": PERMOHONAN_ITEMS}]
        # PIC Operasional tidak boleh lihat Pengaturan Sistem meski punya peran tambahan lain.
        if (semua & {'ADMIN', 'MO', 'VERIFIKATOR'}) and 'PIC_OPERASIONAL' not in semua:
            nav.append({"title": "Pengaturan Sistem", "items": SETTING_ITEMS})
        return nav

    # ── Role spesifik (AUDITOR, PPC, EVALUATOR) — bangun dinamis ─────────────
    seen = set()
    items = []
    def add(key):
        if key not in seen:
            seen.add(key)
            items.append(M[key])

    if semua & {'AUDITOR'}:
        add('audit'); add('perbaikan'); add('laporan')
    if semua & {'PPC'}:
        add('audit')
    if semua & {'EVALUATOR'}:
        add('evaluasi')

    return [{"title": "Tugas Saya", "items": items}] if items else []


BASE_DIR = Path(__file__).resolve().parent.parent

SECRET_KEY = 'django-insecure-ganti-dengan-secret-key-yang-aman-di-production'

DEBUG = False

ALLOWED_HOSTS = ['*']
CSRF_TRUSTED_ORIGINS = [
    'https://sisiro.bspjibandarlampung.com',
    'http://sisiro.bspjibandarlampung.com',
    'http://36.91.220.133:8001',
]

# Aplikasi berjalan di belakang reverse proxy (Cloudflare + nginx-proxy-manager)
# yang meneruskan traffic HTTPS ke Gunicorn lewat HTTP biasa di port 8001.
CSRF_TRUSTED_ORIGINS = [
    'https://sisiro.bspjibandarlampung.com',
]
SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')

INSTALLED_APPS = [
    'unfold',
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'apps.core',
]

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'whitenoise.middleware.WhiteNoiseMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

ROOT_URLCONF = 'sni_project.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [BASE_DIR / 'templates'],
        'APP_DIRS': False,
        'OPTIONS': {
            'loaders': [
                'django.template.loaders.filesystem.Loader',
                'django.template.loaders.app_directories.Loader',
            ],
            'context_processors': [
                'django.template.context_processors.debug',
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
                'apps.core.context_processors.notifikasi_user',
                'apps.core.context_processors.user_role_context',
            ],
        },
    },
]

WSGI_APPLICATION = 'sni_project.wsgi.application'

DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.postgresql',
        'NAME': 'sisiro_db',
        'USER': 'sisiro_user',
        'PASSWORD': 'O8ncqBVOpStSzzCUnb3aFhkOKS1e7VRl',
        'HOST': 'localhost',
        'PORT': '5432',
        'CONN_MAX_AGE': 60,
    }
}

# Cache dengan locmem (in-process, paling cepat untuk single server)
CACHES = {
    'default': {
        'BACKEND': 'django.core.cache.backends.locmem.LocMemCache',
        'LOCATION': 'sisiro-cache',
    }
}

# Session tetap pakai DB agar tidak hilang saat restart
SESSION_ENGINE = 'django.contrib.sessions.backends.db'

AUTH_PASSWORD_VALIDATORS = [
    {'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator'},
    {'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator'},
    {'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator'},
    {'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator'},
]

# Gunakan custom user model dari apps.core
AUTH_USER_MODEL = 'core.User'

LANGUAGE_CODE = 'id-id'
TIME_ZONE = 'Asia/Jakarta'
USE_I18N = True
USE_TZ = True

STATIC_URL = '/static/'
STATIC_ROOT = BASE_DIR / 'staticfiles'
STATICFILES_STORAGE = 'whitenoise.storage.CompressedManifestStaticFilesStorage'

# Konfigurasi media untuk upload file PDF
MEDIA_URL = '/media/'
MEDIA_ROOT = BASE_DIR / 'media'

DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

# ==============================================================================
# KONFIGURASI SFTP — PENGIRIMAN SERTIFIKAT
# Isi dengan data server tujuan sebelum menggunakan fitur kirim sertifikat
# ==============================================================================
SFTP_SERTIFIKAT = {
    'HOST': '36.91.220.134',
    'PORT': 22,
    'USERNAME': 'bspji-node',
    'PASSWORD': 'GantiPassword123',
    'PRIVATE_KEY_PATH': '',
    'REMOTE_DIR': '/home/bspji-node/sertifikat/',
    'TIMEOUT': 15,
}

LOGIN_URL = '/login/'
LOGIN_REDIRECT_URL = '/'
LOGOUT_REDIRECT_URL = '/login/'

STATICFILES_DIRS = [BASE_DIR / 'static']

UNFOLD = {
    "SITE_TITLE": "Sisiro",
    "SITE_HEADER": "Sisiro",
    "SITE_SUBHEADER": "Balai Standardisasi dan Pelayanan Jasa Industri",
    "SITE_ICON": lambda request: static("logo_bspji.png"),
    "THEME": "light",
    "STYLES": [
        lambda request: static("css/unfold_light.css"),
        lambda request: static("css/mdi.css"),
    ],
    "SCRIPTS": [
        lambda request: static("js/admin_notif.js"),
    ],
    "SIDEBAR": {
        "show_search": False,
        "show_all_links": False,
        "navigation": get_navigation,
    },
    "COLORS": {
        "primary": {
            "50": "255 255 255",
            "100": "248 250 252",
            "200": "241 245 249",
            "300": "226 232 240",
            "400": "148 163 184",
            "500": "100 116 139",
            "600": "71 85 105",
            "700": "51 65 85",
            "800": "30 41 59",
            "900": "15 23 42",
            "950": "2 6 23",
        },
    },
}

# WhatsApp Gateway (WAHA)
WAHA_URL     = 'http://36.91.220.133:3000'
WAHA_API_KEY = 'password'
WAHA_SESSION = 'default'
