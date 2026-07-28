from .settings import *  
DATABASES = {"default": {"ENGINE": "django.db.backends.sqlite3", "NAME": BASE_DIR / "demo.sqlite3"}}
EMAIL_BACKEND = "django.core.mail.backends.console.EmailBackend"
DEBUG = True
ALLOWED_HOSTS = ["*"]
