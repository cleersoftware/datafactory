from datetime import date, datetime, timedelta, timezone


def utc_now():
    return datetime.now(timezone.utc)


def ensure_tz_aware(dt):
    """SQLite and MySQL hand back naive datetimes; treat them as UTC."""
    if isinstance(dt, datetime) and dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt


def days_from_now(days):
    return utc_now() + timedelta(days=days)


def today():
    return date.today()
