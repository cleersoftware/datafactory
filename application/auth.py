"""Account logic: sign up, log in, password reset, change password, delete.

Every function returns a Result so pages stay thin and this file stays testable.
"""
from datetime import timedelta

from flask import session

from application.constants import (
    DELETE_GRACE_DAYS,
    PASSWORD_LOCKOUT_ATTEMPTS,
    PASSWORD_LOCKOUT_MINUTES,
    RESET_TOKEN_MINUTES,
    USER_ROLES,
)
from application.responses import Result
from application.security import check_password, hash_password, new_token, session_fingerprint, token_matches
from application.utils import ensure_tz_aware, utc_now
from application.validation import password_problem, valid_email, valid_username
from db import db
from models import User


def normalize_email(email):
    return (email or "").strip().lower()


def login(user):
    """Start a fresh session for this user (prevents session fixation)."""
    session.clear()
    session.permanent = True
    session["user_id"] = user.id
    session["fp"] = session_fingerprint(user)


def logout():
    session.clear()


def create_user(username, email, password, role="user"):
    username = (username or "").strip().lower()
    email = normalize_email(email)

    if not valid_username(username):
        return Result(False, message="Username must be 3-50 characters: letters, numbers, . _ -")
    if not valid_email(email):
        return Result(False, message="Enter a valid email address.")
    if role not in USER_ROLES:
        return Result(False, message="Invalid role.")
    problem = password_problem(password, username=username, email=email)
    if problem:
        return Result(False, message=problem)
    if User.query.filter_by(username=username).first():
        return Result(False, message="That username is taken.")
    if User.query.filter_by(email=email).first():
        return Result(False, message="An account with that email already exists.")

    user = User(username=username, email=email, role=role, password_hash=hash_password(password))
    db.session.add(user)
    db.session.commit()
    return Result(True, data={"user": user}, message="Account created.")


def authenticate(email, password):
    user = User.query.filter_by(email=normalize_email(email)).first()
    invalid = Result(False, message="Invalid email or password.")

    if not user:
        check_password(None, password)  # same timing as a wrong password
        return invalid

    now = utc_now()
    locked_until = ensure_tz_aware(user.locked_until)
    if locked_until and locked_until > now:
        return Result(False, message="Too many attempts. Try again in a few minutes.")

    if not check_password(user.password_hash, password):
        user.failed_login_attempts = (user.failed_login_attempts or 0) + 1
        if user.failed_login_attempts >= PASSWORD_LOCKOUT_ATTEMPTS:
            user.locked_until = now + timedelta(minutes=PASSWORD_LOCKOUT_MINUTES)
            user.failed_login_attempts = 0
        db.session.commit()
        return invalid

    if user.status != "active":
        return Result(False, message="This account is not active.")

    user.failed_login_attempts = 0
    user.locked_until = None
    user.last_seen = now
    db.session.commit()
    return Result(True, data={"user": user})


def start_password_reset(email):
    """Create a reset token. Always looks the same to the caller (no account probing)."""
    user = User.query.filter_by(email=normalize_email(email)).first()
    if not user or user.status != "active":
        return Result(True, message="If that account exists, we've emailed a reset link.")

    raw, hashed = new_token()
    user.reset_token_hash = hashed
    user.reset_token_expires_at = utc_now() + timedelta(minutes=RESET_TOKEN_MINUTES)
    db.session.commit()
    return Result(True, data={"user": user, "token": raw}, message="If that account exists, we've emailed a reset link.")


def user_for_reset_token(user_id, token):
    user = db.session.get(User, user_id) if user_id else None
    if not user or not token_matches(user.reset_token_hash, token):
        return None
    expires = ensure_tz_aware(user.reset_token_expires_at)
    if not expires or expires <= utc_now():
        return None
    return user


def finish_password_reset(user_id, token, password):
    user = user_for_reset_token(user_id, token)
    if not user:
        return Result(False, message="This reset link is invalid or has expired.")
    problem = password_problem(password, username=user.username, email=user.email)
    if problem:
        return Result(False, message=problem)

    user.password_hash = hash_password(password)
    user.reset_token_hash = None
    user.reset_token_expires_at = None
    user.failed_login_attempts = 0
    user.locked_until = None
    db.session.commit()
    return Result(True, data={"user": user}, message="Password updated. You can log in now.")


def change_password(user, current_password, new_password):
    if not check_password(user.password_hash, current_password):
        return Result(False, message="Your current password is incorrect.")
    problem = password_problem(new_password, username=user.username, email=user.email)
    if problem:
        return Result(False, message=problem)

    user.password_hash = hash_password(new_password)
    user.reset_token_hash = None
    db.session.commit()
    return Result(True, message="Password changed. Other devices have been logged out.")


def delete_account(user, password):
    """Soft delete: the account is disabled now and can be purged later (`lombik users purge`)."""
    if not check_password(user.password_hash, password):
        return Result(False, message="Password is incorrect.")
    user.status = "deleted"
    user.delete_at = utc_now() + timedelta(days=DELETE_GRACE_DAYS)
    db.session.commit()
    return Result(True, message="Your account has been deleted.")
