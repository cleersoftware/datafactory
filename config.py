"""All settings live here and come from environment variables (.env locally).

APP_ENV picks the profile: development (default), production or test.
"""
import os
import secrets
from datetime import timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent
# Everything the app writes (datasets, app.db, the secret key) goes here. The desktop app points it at your home folder.
HOME = Path(os.getenv("DATAFACTORY_HOME") or ROOT / "instance").resolve()


def env(name, default=None):
    value = os.getenv(name)
    return default if value in (None, "") else value


def env_bool(name, default=False):
    return str(env(name, default)).lower() in ("1", "true", "yes", "on")


def database_url(url):
    """Accept any common DATABASE_URL and pick an installed driver for it.

    sqlite:///app.db, postgres://..., postgresql://..., mysql://..., mariadb://...
    """
    if not url:
        return f"sqlite:///{HOME / 'app.db'}"
    for prefix in ("postgres://", "postgresql://"):
        if url.startswith(prefix):
            return "postgresql+psycopg://" + url[len(prefix):]
    for prefix in ("mysql://", "mariadb://"):
        if url.startswith(prefix):
            return "mysql+pymysql://" + url[len(prefix):]
    return url


def local_secret():
    """A random key for this computer, made on first start. It never leaves the instance folder."""
    file = HOME / "secret_key"
    HOME.mkdir(parents=True, exist_ok=True)
    if not file.exists():
        file.write_text(secrets.token_urlsafe(64))
        file.chmod(0o600)
    return file.read_text().strip()


def engine_options(url):
    if url.startswith("sqlite"):
        return {}
    options = {"pool_pre_ping": True}
    if url.startswith("mysql"):
        options["pool_recycle"] = 280  # MySQL closes idle connections after a while
    return options


# Content-Security-Policy. Everything is served from your own domain by
# default. If you add a CDN (fonts, Tailwind, analytics...), allow it here.
CSP = (
    "default-src 'self'; "
    "img-src 'self' data: blob:; "
    "style-src 'self' 'unsafe-inline'; "
    "script-src 'self'; "
    "connect-src 'self'; "
    "font-src 'self' data:; "
    "object-src 'none'; "
    "base-uri 'self'; "
    "form-action 'self'; "
    "frame-ancestors 'none'"
)


def load(app, name=None):
    name = name or env("APP_ENV", "development")
    if name not in ("development", "production", "test"):
        raise RuntimeError(f"APP_ENV must be development, production or test (got {name!r})")

    production = name == "production"
    url = database_url(env("DATABASE_URL"))

    if name == "test":
        url = "sqlite://"

    secret = env("SECRET_KEY")
    if not secret:
        if production:
            raise RuntimeError("SECRET_KEY must be set in production.")
        secret = "dev-only-insecure-key" if name == "test" else local_secret()

    if production and not env("DATABASE_URL"):
        raise RuntimeError("DATABASE_URL must be set in production.")

    app.config.update(
        ENV_NAME=name,
        SECRET_KEY=secret,
        APP_NAME=env("APP_NAME", "Data factory"),

        # Where finished datasets are kept, one .sqlite3 file each
        DATASETS_DIR=env("DATASETS_DIR", str(HOME / "datasets")),
        SETTINGS_DIR=str(HOME),
        # Only answer to this computer's own names, so a website can't reach the app through a trick with its address.
        TRUSTED_HOSTS=env("TRUSTED_HOSTS", "127.0.0.1,localhost").split(","),
        SQL_SECONDS=int(env("SQL_SECONDS", 20)),  # longest query in the SQL page and the API

        # Database
        SQLALCHEMY_DATABASE_URI=url,
        SQLALCHEMY_ENGINE_OPTIONS=engine_options(url),

        # Sessions: signed cookies, so any number of workers/servers works.
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
        SESSION_COOKIE_SECURE=production,
        PERMANENT_SESSION_LIFETIME=timedelta(days=int(env("SESSION_DAYS", 30))),

        # CSRF (every POST/PUT/PATCH/DELETE, including HTMX requests)
        WTF_CSRF_ENABLED=name != "test",
        WTF_CSRF_TIME_LIMIT=None,  # token lives as long as the session

        # Rate limiting: in memory, or shared through Redis when REDIS_URL is set.
        # Every page gets RATELIMIT_DEFAULT per user (or IP); login and password pages are stricter;
        # the JSON API gets API_RATELIMIT per token. Add your own with @rate_limit("5 per minute").
        RATELIMIT_ENABLED=name != "test",
        RATELIMIT_STORAGE_URI=env("REDIS_URL", "memory://"),
        RATELIMIT_HEADERS_ENABLED=True,
        RATELIMIT_DEFAULT=env("RATELIMIT_DEFAULT", "1200 per minute"),
        API_RATELIMIT=env("API_RATELIMIT", "1200 per minute"),

        # Cache (@cache.memoize, @cached_page): in memory, or Redis when REDIS_URL is set. Off in tests.
        REDIS_URL=env("REDIS_URL"),
        CACHE_TYPE="NullCache" if name == "test" else ("RedisCache" if env("REDIS_URL") else "SimpleCache"),
        CACHE_REDIS_URL=env("REDIS_URL"),
        CACHE_DEFAULT_TIMEOUT=int(env("CACHE_SECONDS", 300)),
        CACHE_NO_NULL_WARNING=True,

        # Security headers (see application/hooks.py)
        CONTENT_SECURITY_POLICY=env("CONTENT_SECURITY_POLICY", CSP),
        HSTS=production,
        # Number of reverse proxies in front of the app (Railway, Render,
        # Heroku, nginx...). Needed for correct client IPs and https URLs.
        # Set 0 if the app is exposed directly to the internet.
        TRUSTED_PROXIES=int(env("TRUSTED_PROXIES", 1 if production else 0)),

        # Uploads
        MAX_CONTENT_LENGTH=int(env("MAX_UPLOAD_MB", 16)) * 1024 * 1024,

        # Email: console (prints), smtp, resend or memory (tests)
        MAIL_BACKEND="memory" if name == "test" else env("MAIL_BACKEND", "console"),
        MAIL_FROM=env("MAIL_FROM", "no-reply@example.com"),
        MAIL_SERVER=env("MAIL_SERVER", "localhost"),
        MAIL_PORT=int(env("MAIL_PORT", 587)),
        MAIL_USERNAME=env("MAIL_USERNAME"),
        MAIL_PASSWORD=env("MAIL_PASSWORD"),
        MAIL_USE_TLS=env_bool("MAIL_USE_TLS", True),
        MAIL_USE_SSL=env_bool("MAIL_USE_SSL", False),
        RESEND_API_KEY=env("RESEND_API_KEY"),

        # Accounts
        ALLOW_REGISTRATION=env_bool("ALLOW_REGISTRATION", name == "test"),  # Data factory needs no accounts

        TESTING=name == "test",
    )
