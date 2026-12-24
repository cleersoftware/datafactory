import re

from application.constants import PASSWORD_MAX_LENGTH, PASSWORD_MIN_LENGTH

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
USERNAME_RE = re.compile(r"^[a-z0-9_.-]{3,50}$")


def valid_email(email):
    return bool(email) and len(email) <= 255 and bool(EMAIL_RE.match(email))


def valid_username(username):
    return bool(username) and bool(USERNAME_RE.match(username))


def password_problem(password, *, username="", email=""):
    """Return a message describing what's wrong with the password, or None."""
    password = password or ""
    if len(password) < PASSWORD_MIN_LENGTH:
        return f"Password must be at least {PASSWORD_MIN_LENGTH} characters."
    if len(password) > PASSWORD_MAX_LENGTH:
        return f"Password must be at most {PASSWORD_MAX_LENGTH} characters."
    lowered = password.lower()
    if lowered in {username.lower(), email.lower(), (email.split("@")[0]).lower()}:
        return "Password can't be your username or email."
    if len(set(password)) < 4:
        return "Password is too easy to guess."
    return None
