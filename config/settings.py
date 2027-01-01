import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DEBUG = os.environ.get("DEBUG", "1") == "1"
SECRET_KEY = os.environ.get("SECRET_KEY", "dev-only-not-secret")
ALLOWED_HOSTS = ["localhost", "127.0.0.1", "testserver"]
INSTALLED_APPS = ["planner"]
MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.middleware.gzip.GZipMiddleware",
    "django.middleware.common.CommonMiddleware",
]
ROOT_URLCONF = "config.urls"
WSGI_APPLICATION = "config.wsgi.application"
TEMPLATES = [{"BACKEND": "django.template.backends.django.DjangoTemplates", "APP_DIRS": True}]
DATABASES = {}
CACHES = {"default": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache", "TIMEOUT": 3600}}
USE_TZ = True

# Trip assumptions from the assignment.
MAX_RANGE_MILES = 500
MILES_PER_GALLON = 10
# How far off the route a station's city centre may be and still count.
CORRIDOR_MILES = 10
# Only the cheapest station in each stretch this long is considered, to avoid tiny top-ups.
BUCKET_MILES = 25
# A stop is only worth making if it saves at least this much.
STOP_PENALTY_USD = 2
OSRM_URL = os.environ.get("OSRM_URL", "https://router.project-osrm.org")
