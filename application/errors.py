import traceback

from flask import current_app, g, render_template, request
from flask_wtf.csrf import CSRFError
from werkzeug.exceptions import HTTPException

from application.responses import htmx, is_htmx
from db import db


def wants_json():
    return request.path.startswith("/api/") or request.accept_mimetypes.best == "application/json"


def register(app):
    @app.errorhandler(CSRFError)
    def csrf_error(error):
        if is_htmx():
            return htmx(toast="Your session expired. Reload the page and try again.", kind="error", status=400)
        return render_template("errors/error.html", code=400, title="Session expired",
                               message="Reload the page and try again."), 400

    @app.errorhandler(429)
    def too_many_requests(error):
        retry = _retry_after()
        if wants_json():
            response = {"error": "Too many requests", "retry_after": retry}, 429
        elif is_htmx():
            response = htmx(toast="Slow down a little, then try again.", kind="error", status=429)
        else:
            response = render_template("errors/error.html", code=429, title="Slow down",
                                       message=f"That was a lot of requests. Try again in {retry} seconds."), 429
        response = current_app.make_response(response)
        response.headers["Retry-After"] = str(retry)
        return response

    @app.errorhandler(HTTPException)
    def http_error(error):
        if error.code is None or error.code < 400:
            return error  # routing redirects etc.
        if wants_json():
            return {"error": error.description}, error.code
        if is_htmx():
            return htmx(toast=error.description, kind="error", status=error.code)
        return render_template("errors/error.html", code=error.code, title=error.name,
                               message=error.description), error.code

    @app.errorhandler(Exception)
    def unhandled(error):
        current_app.logger.exception("Unhandled exception")
        log_error(error)
        if current_app.debug:
            raise error  # show the interactive debugger
        if wants_json():
            return {"error": "Something went wrong."}, 500
        if is_htmx():
            return htmx(toast="Something went wrong.", kind="error", status=500)
        return render_template("errors/error.html", code=500, title="Something went wrong",
                               message="We've logged the problem."), 500


def _retry_after():
    """Seconds until the limit that was hit resets."""
    import time

    from application.extensions import limiter

    try:
        return max(1, int(limiter.current_limit.reset_at - time.time()))
    except Exception:
        return 60


def log_error(error):
    """Store an exception so `lombik errors` can show it. Never raises."""
    from models import Error

    try:
        db.session.rollback()
        user = getattr(g, "user", None)
        db.session.add(Error(
            exception_type=type(error).__name__,
            message=str(error)[:5000],
            traceback="".join(traceback.format_exception(error))[-20000:],
            method=request.method if request else None,
            path=request.path[:500] if request else None,
            endpoint=request.endpoint,
            user_id=user.id if user else None,
            ip=request.remote_addr,
            user_agent=(request.user_agent.string or "")[:500],
        ))
        db.session.commit()
    except Exception:
        db.session.rollback()
        current_app.logger.exception("Could not store error record")
