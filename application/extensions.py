import hashlib
import os

from flask import current_app, g, request
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from flask_wtf import CSRFProtect
from werkzeug.middleware.proxy_fix import ProxyFix

from db import db, migrate

try:
    from flask_caching import Cache
except ImportError:  # an app updated with `lombik update` before `pip install -r requirements.txt`
    Cache = None

csrf = CSRFProtect()


def _rate_limit_key():
    user = getattr(g, "user", None)
    return f"user:{user.id}" if user else get_remote_address()


def api_rate_limit_key():
    """API requests are counted per token (never stored, only a hash), else per IP."""
    header = request.headers.get("Authorization", "")
    if header.lower().startswith("bearer ") and len(header) > 7:
        return "token:" + hashlib.sha256(header[7:].strip().encode()).hexdigest()[:24]
    return get_remote_address()


limiter = Limiter(key_func=_rate_limit_key)


@limiter.request_filter
def _skip_static():
    return request.endpoint == "static" or request.path.startswith("/static/")


class _NoCache:
    """Stand-in when Flask-Caching isn't installed: everything runs uncached."""

    def init_app(self, app, config=None):
        app.logger.warning("Flask-Caching isn't installed, so caching is off. pip install -r requirements.txt")

    def memoize(self, timeout=None, *args, **kwargs):
        return lambda f: f

    def cached(self, timeout=None, *args, **kwargs):
        return lambda f: f

    def get(self, key):
        return None

    def set(self, key, value, timeout=None):
        return True

    def delete(self, *keys):
        return True

    def delete_memoized(self, *args, **kwargs):
        return True

    def clear(self):
        return True


cache = Cache() if Cache else _NoCache()


def register(app):
    proxies = app.config["TRUSTED_PROXIES"]
    if proxies:
        app.wsgi_app = ProxyFix(app.wsgi_app, x_for=proxies, x_proto=proxies, x_host=proxies, x_prefix=proxies)

    redis_url = app.config.get("REDIS_URL") or os.environ.get("REDIS_URL")
    # Defaults, so apps made before these settings existed work unchanged (config.py can override them all).
    app.config.setdefault("RATELIMIT_DEFAULT", "300 per minute")
    app.config.setdefault("API_RATELIMIT", "120 per minute")
    app.config.setdefault("RATELIMIT_IN_MEMORY_FALLBACK_ENABLED", True)  # Redis down? Count in memory meanwhile.
    if app.testing:
        app.config.setdefault("CACHE_TYPE", "NullCache")
    elif redis_url:
        app.config.setdefault("CACHE_TYPE", "RedisCache")
        app.config.setdefault("CACHE_REDIS_URL", redis_url)
    else:
        app.config.setdefault("CACHE_TYPE", "SimpleCache")
    app.config.setdefault("CACHE_DEFAULT_TIMEOUT", 300)
    app.config.setdefault("CACHE_NO_NULL_WARNING", True)

    db.init_app(app)
    migrate.init_app(app, db)
    csrf.init_app(app)
    limiter.init_app(app)
    cache.init_app(app)

    if not redis_url and not app.debug and not app.testing and os.environ.get("APP_ENV") == "production":
        app.logger.info("Rate limits and the cache are kept in memory, per worker. "
                        "That's fine for one server; set REDIS_URL to share them across workers and servers.")


def limit_api_blueprint(blueprint):
    """Applied to every blueprint under /api/ by application/modules.py."""
    if not getattr(blueprint, "_lombik_api_limited", False):  # create_app can run more than once (tests)
        limiter.limit(lambda: current_app.config["API_RATELIMIT"], key_func=api_rate_limit_key)(blueprint)
        blueprint._lombik_api_limited = True
