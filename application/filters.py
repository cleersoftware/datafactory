"""Jinja filters. Every one of them, with an example:

    Dates and times (shown in the user's time zone)
      {{ order.created_at | datetime }}       2026-03-04 14:30      (any strftime format: datetime("%d %b"))
      {{ order.created_at | date }}           2026-03-04
      {{ order.created_at | timeonly }}       14:30
      {{ order.created_at | longdate }}       Wednesday, March 04
      {{ order.created_at | timesince }}      3 hours ago
      {{ order.due_at | timeuntil }}          in 2 days   ·   tomorrow   ·   3 hours ago (if it's past)

    Words
      {{ "car" | pluralize }}                 cars        {{ "car" | pluralize(cars|length) }}  car / cars
      {{ "people" | singularize }}            person
      {{ user.username | possessive }}        Anna's   ·   James'
      {{ "first_name" | proper }}             First Name
      {{ "first_name" | label }}              First name
      {{ "Hello, World!" | normalize }}       hello_world
      {{ post.body | wordcount }}             128
      {{ user.username | initials }}          AK
      {{ tags | sentence }}                   red, green and blue   ·   sentence("or")
      {{ user.email | mask_email }}           a***@example.com
      {{ row.name | highlight(request.args.q) }}   the search term wrapped in <mark>

    Numbers and data
      {{ 1234567 | number }}                  1,234,567   ·   number(2) for decimals
      {{ 1234567 | compact }}                 1.2M
      {{ 3 | ordinal }}                       3rd
      {{ 0.256 | percent }}                   26%         ·   percent(1) -> 25.6%
      {{ upload.size | filesize }}            1.4 MB
      {{ 3725 | duration }}                   1h 2m       (seconds; a timedelta works too)
      {{ settings | json_nosort }}            pretty JSON, keys in their original order
      {{ value | display }}                   any column value, made readable (used by the CRUD pages)

The word helpers are plain functions in application/strings.py, for your Python code too.
"""
import json
from datetime import date, datetime
from decimal import Decimal
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from flask import g
from markupsafe import Markup, escape

from application import strings
from application.utils import ensure_tz_aware, utc_now


def _local(dt):
    dt = ensure_tz_aware(dt)
    tz = getattr(g.get("user"), "timezone", None) or "UTC"
    try:
        return dt.astimezone(ZoneInfo(tz))
    except ZoneInfoNotFoundError:
        return dt


def datetime_filter(dt, fmt="%Y-%m-%d %H:%M"):
    return _local(dt).strftime(fmt) if isinstance(dt, datetime) else ("" if dt is None else dt)


def date_filter(dt, fmt="%Y-%m-%d"):
    if isinstance(dt, datetime):
        return _local(dt).strftime(fmt)
    return dt.strftime(fmt) if isinstance(dt, date) else ("" if dt is None else dt)


def timesince(dt):
    if not isinstance(dt, datetime):
        return ""
    seconds = int((utc_now() - ensure_tz_aware(dt)).total_seconds())
    future = seconds < 0
    seconds = abs(seconds)
    for unit, size in (("year", 31536000), ("month", 2592000), ("week", 604800), ("day", 86400),
                       ("hour", 3600), ("minute", 60)):
        if seconds >= size:
            n = seconds // size
            text = f"{n} {unit}{'s' if n != 1 else ''}"
            return f"in {text}" if future else f"{text} ago"
    return "just now"


def timeonly(dt, fmt="%H:%M"):
    return _local(dt).strftime(fmt) if isinstance(dt, datetime) else ("" if dt is None else dt)


def longdate(dt, fmt="%A, %B %d"):
    return date_filter(dt, fmt)


def timeuntil(dt):
    """Time until a future moment: "in 5 minutes", "tomorrow", "in 3 months". Past moments read as timesince."""
    if not isinstance(dt, datetime):
        return ""
    seconds = int((ensure_tz_aware(dt) - utc_now()).total_seconds())
    if seconds < 0:
        return timesince(dt)
    if seconds < 60:
        return "now"
    if 86400 <= seconds < 172800:
        return "tomorrow"
    for unit, size in (("year", 31536000), ("month", 2592000), ("week", 604800), ("day", 86400),
                       ("hour", 3600), ("minute", 60)):
        if seconds >= size:
            n = seconds // size
            return f"in {n} {unit}{'s' if n != 1 else ''}"
    return "now"


def pluralize(word, count=None):
    """{{ "car" | pluralize }} -> cars.  {{ "car" | pluralize(n) }} -> car when n is 1, else cars."""
    if count is not None:
        if not isinstance(count, (int, float, Decimal)):
            count = len(count)  # a list or query result works too
        if count == 1:
            return word or ""
    return strings.plural(word)


def json_nosort(value, indent=2):
    """Pretty JSON that keeps the keys in their original order."""
    return json.dumps(value, indent=indent, sort_keys=False, ensure_ascii=False, default=str)


def ordinal(value):
    """1 -> 1st, 2 -> 2nd, 11 -> 11th, 23 -> 23rd."""
    try:
        n = int(value)
    except (TypeError, ValueError):
        return value
    suffix = "th" if 10 <= n % 100 <= 20 else {1: "st", 2: "nd", 3: "rd"}.get(n % 10, "th")
    return f"{n}{suffix}"


def percent(value, decimals=0):
    """0.256 -> 26%. Give it a fraction, not a number out of 100."""
    try:
        return f"{float(value) * 100:.{decimals}f}%"
    except (TypeError, ValueError):
        return value


def filesize(value):
    """1468006 -> 1.4 MB."""
    try:
        size = float(value)
    except (TypeError, ValueError):
        return value
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if abs(size) < 1000 or unit == "TB":
            return f"{size:.0f} {unit}" if unit == "B" else f"{size:.1f}".rstrip("0").rstrip(".") + f" {unit}"
        size /= 1000


def duration(value):
    """3725 seconds (or a timedelta) -> 1h 2m. Under a minute: 45s."""
    seconds = int(value.total_seconds() if hasattr(value, "total_seconds") else value or 0)
    days, rest = divmod(abs(seconds), 86400)
    hours, rest = divmod(rest, 3600)
    minutes, secs = divmod(rest, 60)
    parts = [f"{n}{u}" for n, u in ((days, "d"), (hours, "h"), (minutes, "m")) if n][:2]
    return ("-" if seconds < 0 else "") + (" ".join(parts) if parts else f"{secs}s")


def highlight(text, term):
    """Wrap each match of `term` in <mark>, safely escaped: {{ row.name | highlight(request.args.q) }}."""
    text = "" if text is None else str(text)
    if not term:
        return text
    import re

    pattern = re.compile(re.escape(str(term)), re.IGNORECASE)
    out, last = [], 0
    for m in pattern.finditer(text):
        out += [escape(text[last:m.start()]), Markup("<mark>"), escape(m.group(0)), Markup("</mark>")]
        last = m.end()
    out.append(escape(text[last:]))
    return Markup("").join(out)


def number(value, decimals=0):
    try:
        return f"{float(value):,.{decimals}f}"
    except (TypeError, ValueError):
        return value


def compact(value):
    try:
        value = float(value)
    except (TypeError, ValueError):
        return value
    for suffix, size in (("B", 1e9), ("M", 1e6), ("K", 1e3)):
        if abs(value) >= size:
            return f"{value / size:.1f}".rstrip("0").rstrip(".") + suffix
    return f"{value:g}"


def label(name):
    """"created_at" -> "Created at"."""
    name = name[:-3] if name.endswith("_id") else name
    return name.replace("_", " ").capitalize()


def display(value):
    """Human-friendly rendering of any column value (used by generated CRUD)."""
    if value is None or value == "":
        return Markup('<span class="muted">—</span>')
    if isinstance(value, bool):
        return "Yes" if value else "No"
    if isinstance(value, datetime):
        return datetime_filter(value)
    if isinstance(value, date):
        return value.isoformat()
    if isinstance(value, (Decimal, float)):
        return number(value, 2)
    if isinstance(value, (list, tuple)) and not isinstance(value, str):
        return ", ".join(str(v) for v in value)
    text = str(value)
    return text if len(text) <= 120 else text[:117] + "…"


def register(app):
    app.add_template_filter(datetime_filter, "datetime")
    app.add_template_filter(date_filter, "date")
    app.add_template_filter(timesince)
    app.add_template_filter(number)
    app.add_template_filter(compact)
    app.add_template_filter(label)
    app.add_template_filter(display)
    app.add_template_filter(timeonly)
    app.add_template_filter(longdate)
    app.add_template_filter(timeuntil)
    app.add_template_filter(pluralize)
    app.add_template_filter(json_nosort)
    app.add_template_filter(strings.singular, "singularize")
    app.add_template_filter(strings.possessive)
    app.add_template_filter(strings.proper)
    app.add_template_filter(strings.normalize)
    app.add_template_filter(strings.wordcount)
    app.add_template_filter(strings.initials)
    app.add_template_filter(strings.sentence)
    app.add_template_filter(strings.mask_email)
    app.add_template_filter(ordinal)
    app.add_template_filter(percent)
    app.add_template_filter(filesize)
    app.add_template_filter(duration)
    app.add_template_filter(highlight)
