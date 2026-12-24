from flask import current_app, g, request, send_from_directory, session

from application.security import session_fingerprint
from application.utils import utc_now
from db import db


def _load_user():
    from models import User

    g.user = None
    user_id = session.get("user_id")
    if not user_id:
        return
    user = db.session.get(User, user_id)
    # Drop the session if the user is gone, disabled, or changed their password.
    if not user or user.status != "active" or session.get("fp") != session_fingerprint(user):
        session.clear()
        return
    g.user = user


def _security_headers(response):
    headers = response.headers
    headers.setdefault("X-Content-Type-Options", "nosniff")
    headers.setdefault("X-Frame-Options", "DENY")
    headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
    headers.setdefault("Permissions-Policy", "camera=(), microphone=(), geolocation=()")
    headers.setdefault("Cross-Origin-Opener-Policy", "same-origin")
    csp = current_app.config.get("CONTENT_SECURITY_POLICY")
    if csp:
        headers.setdefault("Content-Security-Policy", csp)
    if current_app.config.get("HSTS") and request.is_secure:
        headers.setdefault("Strict-Transport-Security", "max-age=31536000; includeSubDomains")
    if g.get("user"):
        headers.setdefault("Cache-Control", "private, no-store")
    # HTMX: let the browser cache full pages and fragments separately.
    headers.add("Vary", "HX-Request")
    return response


def register(app):
    app.before_request(_load_user)
    app.after_request(_security_headers)

    from application.charts import chart

    app.add_template_global(chart)

    @app.context_processor
    def globals_for_templates():
        return {"current_user": g.get("user"), "app_name": current_app.config["APP_NAME"]}

    @app.get("/robots.txt")
    @app.get("/manifest.json")
    @app.get("/favicon.ico")
    def root_files():
        name = request.path.lstrip("/")
        if name == "favicon.ico":
            return send_from_directory(app.static_folder, "icons/favicon.ico")
        return send_from_directory(app.static_folder, name)

    @app.get("/health")
    def health():
        return {"ok": True, "time": utc_now().isoformat()}
