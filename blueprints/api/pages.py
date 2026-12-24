"""Read datasets from Python, R, Excel, Power BI or anything else that can open a link.

    /api/datasets                          every dataset
    /api/latest/items.csv                  a whole table (`latest` or a dataset's own name)
    /api/latest/orders.json?limit=100      rows as JSON, with &offset= for the next ones
    /api/latest/query.csv?sql=SELECT ...   the result of a query (also .json, also as POST)
    /api/latest/dataset.sqlite3            the file

There is no login: everything here is made up, and the app only listens on your own computer.
"""
from flask import Response, abort, jsonify, request, send_file

from application.extensions import csrf
from blueprints.datasets import services
from blueprints.datasets.pages import rows_as_csv
from warehouse import schema
from warehouse.export import csv_lines

from . import api_bp

csrf.exempt(api_bp)  # nothing here changes anything
MOST_ROWS = 100_000


@api_bp.get("/datasets")
def datasets():
    return jsonify([{k: d[k] for k in ("slug", "name", "first_day", "last_moment", "size", "path", "rows", "settings")}
                    for d in services.all_datasets()])


@api_bp.get("/<slug>/tables")
def tables(slug):
    services.path_of(slug)
    return jsonify({t.name: {"about": t.about, "columns": {c.name: c.about for c in t.columns}} for t in schema.TABLES})


@api_bp.get("/<slug>/dataset.sqlite3")
def file(slug):
    path = services.path_of(slug)
    return send_file(path, mimetype="application/vnd.sqlite3", as_attachment=True, download_name=path.name)


@api_bp.route("/<slug>/query.<kind>", methods=["GET", "POST"])
def query(slug, kind):
    body = request.get_json(silent=True)
    sql = request.args.get("sql") or (body.get("sql") if isinstance(body, dict) else None) or request.form.get("sql", "")
    if kind not in ("csv", "json"):
        abort(404)
    result = services.run_sql(slug, str(sql), MOST_ROWS * 20 if kind == "csv" else MOST_ROWS)
    if not result:
        return jsonify(error=result.message), 400
    if kind == "csv":
        return Response(rows_as_csv(result.data), mimetype="text/csv")
    return jsonify(columns=result.data["columns"], rows=[list(r) for r in result.data["rows"]], more=result.data["more"])


@api_bp.get("/<slug>/<name>.<kind>")
def table(slug, name, kind):
    if name not in schema.BY_NAME and name not in schema.VIEWS or kind not in ("csv", "json"):
        abort(404, "There is no such table. /api/<dataset>/tables lists them.")
    path = services.path_of(slug)
    limit, offset = request.args.get("limit", None, int), max(0, request.args.get("offset", 0, int))
    if kind == "csv":
        tail = f" LIMIT {max(0, limit)} OFFSET {offset}" if limit is not None else f" LIMIT -1 OFFSET {offset}" if offset else ""
        return Response(csv_lines(path, f"SELECT * FROM {name}{tail}"), mimetype="text/csv")
    limit = min(MOST_ROWS, max(0, 1000 if limit is None else limit))
    return jsonify(services.select(slug, f"SELECT * FROM {name} LIMIT {limit} OFFSET {offset}"))
