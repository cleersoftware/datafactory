"""Chart data in one line, the same on SQLite, Postgres and MySQL.

    per_day(Order)                               {"Dec 08": 3, "Dec 09": 0, ...}  (last 14 days, zeros filled)
    per_day(Order, value=Order.pallets, days=7)  sum per day instead of count
    per_day(Order.query.filter_by(client=c))     any query works
    per_month(Invoice, value=Invoice.total)
    count_by(Order.status)                       {"open": 12, "shipped": 30}
    sum_by(Order.client, Order.pallets)          {"Atlas": 120, ...}

In a template:  {{ chart("bar", per_day(Order)) }}   {{ chart("donut", count_by(Order.status)) }}
Several series: {{ chart("line", {"In": per_day(Inbound), "Out": per_day(Outbound)}) }}
"""
import json
from collections import OrderedDict
from datetime import date, datetime, timedelta

from markupsafe import Markup, escape
from sqlalchemy import func

from application.utils import ensure_tz_aware, utc_now
from db import db

KINDS = ("bar", "line", "donut")


def _query(source):
    return source if hasattr(source, "statement") else source.query


def _model(query):
    return query.column_descriptions[0]["entity"]


def _bucketed(source, by, value, start, key, labels):
    query = _query(source)
    model = _model(query)
    by = by if by is not None else model.created_at
    columns = [by] + ([value] if value is not None else [])
    rows = query.filter(by >= start).with_entities(*columns).all()
    totals = OrderedDict((label, 0) for label in labels.values())
    for row in rows:
        when = row[0]
        if isinstance(when, datetime):
            when = ensure_tz_aware(when).date()
        label = labels.get(key(when))
        if label is not None:
            totals[label] += 1 if value is None else (row[1] or 0)
    return {k: float(v) if not isinstance(v, int) else v for k, v in totals.items()}


def per_day(source, by=None, value=None, days=14, fmt="%b %d"):
    """Count (or sum `value`) per day for the last `days` days, oldest first."""
    today = utc_now().date()
    first = today - timedelta(days=days - 1)
    labels = OrderedDict((first + timedelta(days=i), (first + timedelta(days=i)).strftime(fmt)) for i in range(days))
    start = datetime.combine(first, datetime.min.time())
    return _bucketed(source, by, value, start, lambda d: d, labels)


def per_month(source, by=None, value=None, months=12, fmt="%b %Y"):
    """Count (or sum `value`) per month for the last `months` months."""
    today = utc_now().date().replace(day=1)
    keys = []
    year, month = today.year, today.month
    for _ in range(months):
        keys.append((year, month))
        month -= 1
        if month == 0:
            year, month = year - 1, 12
    keys.reverse()
    labels = OrderedDict((k, date(k[0], k[1], 1).strftime(fmt)) for k in keys)
    start = datetime(keys[0][0], keys[0][1], 1)
    return _bucketed(source, by, value, start, lambda d: (d.year, d.month), labels)


def count_by(column, query=None, top=None):
    """{value: count} for a column, biggest first."""
    q = (query or db.session.query(column)).with_entities(column, func.count()).group_by(column)
    rows = sorted(q.all(), key=lambda r: r[1], reverse=True)
    rows = rows[:top] if top else rows
    return {("—" if k is None else str(k)): n for k, n in rows}


def sum_by(column, value, query=None, top=None):
    """{value: sum(value)} for a column, biggest first."""
    q = (query or db.session.query(column)).with_entities(column, func.sum(value)).group_by(column)
    rows = sorted(q.all(), key=lambda r: r[1] or 0, reverse=True)
    rows = rows[:top] if top else rows
    return {("—" if k is None else str(k)): float(n or 0) for k, n in rows}


def chart(kind, data, height=None, unit=None, stacked=False, **attrs):
    """Render a chart element: {{ chart("bar", data, unit="pal") }}."""
    if kind not in KINDS:
        raise ValueError(f"chart kind must be one of {KINDS}")
    parts = [f"data=\"{escape(json.dumps(data, default=str))}\""]
    if height:
        parts.append(f'height="{int(height)}"')
    if unit:
        parts.append(f'unit="{escape(unit)}"')
    if stacked:
        parts.append("stacked")
    parts += [f'{escape(k.replace("_", "-"))}="{escape(v)}"' for k, v in attrs.items()]
    return Markup(f"<{kind}-chart {' '.join(parts)}></{kind}-chart>")
