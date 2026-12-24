"""Search, sort and paginate any query from the URL: ?q=foo&sort=-created_at&page=2

    page = listing(Product.query, search=["name", "description"], sort="-created_at")
    page.items, page.pages, page.total, page.has_next ...
"""
from flask import request
from sqlalchemy import String, Text, cast, or_


def search(query, fields, q=None):
    q = (request.args.get("q", "") if q is None else q).strip()
    if not q or not fields:
        return query
    model = query.column_descriptions[0]["entity"]
    terms = []
    for name in fields:
        column = getattr(model, name)
        if not isinstance(column.type, (String, Text)):
            column = cast(column, String)
        terms.append(column.ilike(f"%{q}%"))
    return query.filter(or_(*terms))


def sort(query, default="-created_at", allowed=None):
    """Sort by ?sort=name or ?sort=-name. Only real columns (or `allowed`) are accepted."""
    model = query.column_descriptions[0]["entity"]
    key = request.args.get("sort") or default
    if not key:
        return query
    name = key.lstrip("-")
    columns = model.__table__.columns
    if name not in columns or (allowed is not None and name not in allowed):
        name, key = default.lstrip("-"), default
        if name not in columns:
            return query
    column = columns[name]
    return query.order_by(column.desc() if key.startswith("-") else column.asc())


def listing(query, search_fields=(), default_sort="-created_at", per_page=25, sortable=None):
    query = sort(search(query, list(search_fields)), default_sort, sortable)
    return query.paginate(per_page=per_page, max_per_page=100, error_out=False)
