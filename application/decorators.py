"""View decorators.

    @login_required                 logged-in users only
    @roles_required("editor")       users with one of these roles
    @admin_required                 admins and superusers
    @rate_limit("5 per minute")     at most this often, per user (or per IP when logged out)
    @cached_page(60)                serve a public page from the cache for 60 seconds

For any function (not just views): @cache.memoize(300), from application.extensions import cache.
"""
from functools import wraps

from flask import abort, current_app, g, request, session, url_for
from flask_wtf.csrf import generate_csrf

from application.extensions import cache, limiter
from application.flash import Flash
from application.responses import is_htmx, redirect_to


def login_required(view):
    """Only logged-in users. Others are sent to the login page and brought back after."""

    @wraps(view)
    def wrapper(*args, **kwargs):
        if not g.user:
            Flash.warning("Please log in to continue.")
            return redirect_to(url_for("auth_bp.login", next=request.full_path.rstrip("?")))
        return view(*args, **kwargs)

    return wrapper


def roles_required(*roles):
    """Only users with one of these roles, e.g. @roles_required("admin", "superuser")."""

    def decorator(view):
        @wraps(view)
        @login_required
        def wrapper(*args, **kwargs):
            if g.user.role not in roles:
                abort(403)
            return view(*args, **kwargs)

        return wrapper

    return decorator


admin_required = roles_required("admin", "superuser")


def rate_limit(limit, per="user", methods=None):
    """@rate_limit("5 per minute"), "100 per hour", "10/second; 1000/day".

    Counts per logged-in user, or per IP for visitors (per="ip" always counts per IP).
    methods=["POST"] limits only those methods. Going over gives a 429 "Slow down" page (JSON for the API).
    """
    from flask_limiter.util import get_remote_address

    return limiter.limit(limit, methods=methods, key_func=get_remote_address if per == "ip" else None)


def cached_page(timeout=60):
    """Serve a public page from the cache: @cached_page(60).

    Only for visitors who aren't logged in (logged-in users always get a fresh page, so nobody
    sees someone else's name or data) and only for successful GET requests. HTMX partials are
    cached separately from full pages, and each visitor still gets their own CSRF token, so
    forms on a cached page keep working. For per-user data, use @cache.memoize on a function.
    """
    def decorator(view):
        @wraps(view)
        def wrapper(*args, **kwargs):
            if request.method != "GET" or g.get("user") or session.get("_flashes"):
                return view(*args, **kwargs)
            key = f"page:{'hx:' if is_htmx() else ''}{request.full_path}"
            token = generate_csrf()
            try:
                hit = cache.get(key)
            except Exception:  # cache backend down (e.g. Redis): just render the page
                current_app.logger.warning("cached_page: cache unavailable", exc_info=True)
                return view(*args, **kwargs)
            if hit:
                body, mimetype, cached_token = hit
                return current_app.response_class(body.replace(cached_token, token), mimetype=mimetype)
            response = current_app.make_response(view(*args, **kwargs))
            if response.status_code == 200 and not response.direct_passthrough:
                try:
                    cache.set(key, (response.get_data(as_text=True), response.mimetype, token), timeout=timeout)
                except Exception:
                    current_app.logger.warning("cached_page: could not store the page", exc_info=True)
            return response

        return wrapper

    return decorator
