import os


SECRET_KEY = os.environ["LETSGO_SECRET_KEY"]
ROOT_URLCONF = "config.urls"
INSTALLED_APPS = [
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
]
DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": os.environ.get("LETSGO_DB_NAME", "lets_go"),
        "USER": os.environ.get("LETSGO_DB_USER", "lets_go"),
        "PASSWORD": os.environ["LETSGO_DB_PASSWORD"],
        "HOST": os.environ.get("LETSGO_DB_HOST", "127.0.0.1"),
        "PORT": os.environ.get("LETSGO_DB_PORT", "55432"),
    }
}
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"
