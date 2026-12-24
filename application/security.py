import hashlib
import secrets

from werkzeug.security import check_password_hash, generate_password_hash

# Used to make "unknown email" take as long as "wrong password".
_DUMMY_HASH = generate_password_hash("lombik-timing-equaliser")


def hash_password(password):
    return generate_password_hash(password)


def check_password(password_hash, password):
    if not password_hash:
        check_password_hash(_DUMMY_HASH, password or "")
        return False
    return check_password_hash(password_hash, password or "")


def new_token():
    """Return (raw_token, token_hash). Send the raw token, store only the hash."""
    raw = secrets.token_urlsafe(32)
    return raw, hash_token(raw)


def hash_token(token):
    return hashlib.sha256(token.encode()).hexdigest()


def token_matches(stored_hash, token):
    if not stored_hash or not token:
        return False
    return secrets.compare_digest(stored_hash, hash_token(token))


def session_fingerprint(user):
    """Changes whenever the password changes, which logs out every other session."""
    return hashlib.sha256(f"{user.id}:{user.password_hash}".encode()).hexdigest()[:16]
