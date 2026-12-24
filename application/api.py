"""JSON API helpers used by modules generated with `--api`.

API requests authenticate with a personal token, never with the session cookie,
so they can't be forged from another site (that's why API blueprints skip CSRF).

    lombik users token ann@example.com          prints a new token (shown once)
    curl -H "Authorization: Bearer lk_..." https://yourapp/api/parts/
"""
import json
from datetime import date, datetime, time
from decimal import Decimal
from functools import wraps

from flask import g, jsonify, request
from werkzeug.datastructures import MultiDict

from application.security import hash_token, new_token
from db import db

TOKEN_PREFIX = "lk_"


def issue_token(user):
    """Create a new API token for a user (replaces the old one). Returns the raw token."""
    raw, _ = new_token()
    raw = TOKEN_PREFIX + raw
    user.api_token_hash = hash_token(raw)
    db.session.commit()
    return raw


def revoke_token(user):
    user.api_token_hash = None
    db.session.commit()


def _token_user():
    from models import User

    header = request.headers.get("Authorization", "")
    scheme, _, token = header.partition(" ")
    if scheme.lower() != "bearer" or not token.startswith(TOKEN_PREFIX):
        return None
    user = User.query.filter_by(api_token_hash=hash_token(token.strip())).first()
    return user if user and user.status == "active" else None


def api_token_required(view=None, *, admin=False):
    """Require `Authorization: Bearer <token>`. Use admin=True for admins only."""

    def decorator(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            user = _token_user()
            if not user:
                return error("Missing or invalid API token.", 401)
            if admin and not user.is_admin:
                return error("Admins only.", 403)
            g.user = user
            return fn(*args, **kwargs)

        return wrapper

    return decorator(view) if view else decorator


def error(message, status=400, fields=None):
    body = {"error": message}
    if fields:
        body["fields"] = fields
    return jsonify(body), status


def form_input(form=None):
    """The JSON body as form data, so the module's Form validates API input too.

    With a bound form (PATCH), fields missing from the JSON keep their current value.
    """
    data = request.get_json(silent=True)
    if data is None:
        data = {}
    if not isinstance(data, dict):
        data = {"__invalid__": True}
    out = MultiDict()

    def put(key, value):
        if isinstance(value, bool):
            out.add(key, "1" if value else "")
        elif value is None:
            out.add(key, "")
        elif isinstance(value, (dict, list)) and not isinstance(value, str):
            out.add(key, json.dumps(value))
        else:
            out.add(key, str(value))

    if form is not None:
        for f in form:
            if f.name not in data:
                current = f.value
                if f.kind == "checkbox":
                    put(f.name, bool(current))
                elif f.kind == "select" and getattr(f, "multiple", False):
                    for v in current or []:
                        out.add(f.name, str(v))
                else:
                    put(f.name, f.display_value)
    for key, value in data.items():
        if isinstance(value, list) and form is not None and any(f.name == key and getattr(f, "multiple", False) for f in form):
            for v in value:
                out.add(key, str(v))
        else:
            put(key, value)
    return out


def to_json(value):
    if isinstance(value, (datetime, date, time)):
        return value.isoformat()
    if isinstance(value, Decimal):
        return str(value)
    if isinstance(value, db.Model):
        return getattr(value, "id", str(value))
    if isinstance(value, (list, tuple)):
        return [to_json(v) for v in value]
    return value


def to_dict(obj, fields):
    return {name: to_json(getattr(obj, name, None)) for name in fields}
