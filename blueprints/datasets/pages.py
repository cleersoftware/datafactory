import json
from datetime import date
from urllib.parse import quote

from flask import Response, abort, current_app, jsonify, make_response, redirect, render_template, request, send_file, url_for

from application.flash import Flash
from application.responses import redirect_to
from warehouse import export, schema

from . import datasets_bp, services

PER_PAGE = 50


@datasets_bp.get("/")
def index():
    return render_template("datasets/index.html", datasets=services.all_datasets())


# ---------------------------------------------------------------- progress
@datasets_bp.get("/jobs/<job_id>")
def job(job_id):
    """Asked for twice a second while a dataset is being made."""
    found = services.jobs.get(job_id)
    if not found:
        return redirect_to(url_for(".index"))
    if found["state"] == "done":
        Flash.ok(f"{found['name']} is ready.")
        url = url_for(".overview", slug=found["slug"])
        response = make_response("", 200)
        if request.headers.get("HX-Request"):
            response.headers["HX-Trigger"] = json.dumps({"job:done": {"url": url}})
            return response
        return redirect(url)
    template = "datasets/_job.html" if request.headers.get("HX-Request") and not request.headers.get("HX-Boosted") else "datasets/job.html"
    return render_template(template, job=found)


@datasets_bp.post("/jobs/<job_id>/stop")
def stop(job_id):
    if job_id in services.jobs:
        services.jobs[job_id]["stop"] = True
    return redirect(url_for(".job", job_id=job_id), 303)


# ---------------------------------------------------------------- one dataset
@datasets_bp.get("/<slug>/")
def overview(slug):
    d = services.one(slug)
    one = lambda sql: services.select(slug, sql)[0]
    facts = one("""SELECT
        (SELECT COUNT(*) FROM orders WHERE order_status = 'SHIPPED') AS shipped,
        (SELECT ROUND(100.0 * AVG(shipped_at <= ship_by), 1) FROM orders WHERE order_status = 'SHIPPED') AS on_time,
        (SELECT COUNT(*) FROM orders WHERE order_status IN ('NEW', 'PICKED')) AS open_orders,
        (SELECT COUNT(*) FROM aisles WHERE is_open = 1) AS open_aisles,
        (SELECT ROUND(100.0 * COUNT(DISTINCT n.location_code) / (SELECT COUNT(*) FROM locations WHERE location_type = 'RESERVE' AND is_blocked = 0), 0)
           FROM inventory n JOIN locations l USING (location_code) WHERE l.location_type = 'RESERVE' AND l.is_blocked = 0) AS full""")
    bucket = "date(created_at)" if d["settings"]["days"] <= 45 else "date(created_at, '-6 days', 'weekday 1')"
    orders = {r["k"]: r["n"] for r in services.select(slug, f"SELECT {bucket} AS k, COUNT(*) AS n FROM orders GROUP BY k ORDER BY k")}
    if d["settings"]["days"] > 45 and len(orders) > 3:           # the first and last week are cut off, which looks like a crash
        orders = dict(list(orders.items())[1:-1])
    orders = {date.fromisoformat(k).strftime("%b %d"): n for k, n in orders.items()} if len(orders) < 52 else orders
    types = {r["k"].capitalize(): r["n"] for r in services.select(slug, """SELECT transaction_type AS k, COUNT(*) AS n FROM transactions
                                                                          GROUP BY k ORDER BY n DESC""")}
    return render_template("datasets/overview.html", d=d, facts=facts, orders=orders, types=types, tables=schema.TABLES,
                           weekly="weekday" in bucket, dialects=export.DIALECTS)


@datasets_bp.post("/<slug>/delete")
def delete(slug):
    name = services.one(slug)["name"]
    services.delete(slug)
    Flash.ok(f"{name} is deleted.")
    return redirect_to(url_for(".index"))


@datasets_bp.get("/<slug>/tables/")
@datasets_bp.get("/<slug>/tables/<name>")
def table(slug, name="items"):
    """Browse a table or view: search in one column, sort, page."""
    d = services.one(slug)
    if name in schema.BY_NAME:
        t = schema.BY_NAME[name]
        about, columns = t.about, [(c.name, c.about, c.type) for c in t.columns]
    elif name in schema.VIEWS:
        about = schema.VIEWS[name][0]
        columns = [(c, "", "") for c in services.select(slug, f"SELECT * FROM {name} LIMIT 1")[0]]
    else:
        abort(404)
    names = [c[0] for c in columns]
    column, text = request.args.get("column", names[0]), request.args.get("q", "").strip()
    column = column if column in names else names[0]
    sort = request.args.get("sort", "")
    where, params = "", []
    if text:
        where = f" WHERE {column} LIKE ? ESCAPE '\\'"
        params = ["%" + text.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_") + "%"]
    order = f" ORDER BY {sort.lstrip('-')}{' DESC' if sort.startswith('-') else ''}" if sort.lstrip("-") in names else ""
    total = services.select(slug, f"SELECT COUNT(*) AS n FROM {name}{where}", params)[0]["n"]
    pages = max(1, -(-total // PER_PAGE))
    page = min(max(1, request.args.get("page", 1, int)), pages)
    rows = services.select(slug, f"SELECT * FROM {name}{where}{order} LIMIT {PER_PAGE} OFFSET {(page - 1) * PER_PAGE}", params)
    return render_template("datasets/table.html", d=d, name=name, about=about, columns=columns, rows=rows, total=total, page=page, pages=pages,
                           tables=schema.TABLES, views=schema.VIEWS, column=column, q=text, sort=sort)


# ---------------------------------------------------------------- floor plan
@datasets_bp.get("/<slug>/map")
def floor_plan(slug):
    levels = services.select(slug, "SELECT MAX(levels) AS n FROM aisles")[0]["n"]
    return render_template("datasets/map.html", d=services.one(slug), levels=levels)


@datasets_bp.get("/<slug>/map.json")
def map_data(slug):
    """Compact rows for the drawing: aisle, level, bin, zone, blocked, how full (0-100), picks."""
    rows = services.select(slug, """
        SELECT l.aisle, l.rack_level AS level, l.bin, l.zone, l.is_blocked AS blocked, l.location_code AS code,
               CAST(COALESCE(MIN(100, s.fill), 0) AS INTEGER) AS fill, COALESCE(p.n, 0) AS picks
        FROM locations l
        LEFT JOIN (SELECT n.location_code, MAX(1, SUM(100.0 * n.quantity /
                          CASE WHEN n.location_code = i.home_location THEN i.pick_max_qty ELSE i.units_per_pallet END)) AS fill
                   FROM inventory n JOIN items i USING (item_id) GROUP BY n.location_code) s ON s.location_code = l.location_code
        LEFT JOIN (SELECT from_location, COUNT(*) AS n FROM transactions WHERE transaction_type = 'PICK' GROUP BY 1) p
               ON p.from_location = l.location_code
        WHERE l.aisle IS NOT NULL ORDER BY l.location_id""")
    aisles = services.select(slug, "SELECT aisle, zone, rack_type, first_bin, last_bin, levels, is_open FROM aisles ORDER BY aisle")
    response = jsonify(aisles=aisles, cells=[[r["aisle"], r["level"], r["bin"], r["blocked"], r["fill"], r["picks"], r["code"]] for r in rows])
    response.headers["Cache-Control"] = "private, max-age=60"
    return response


@datasets_bp.get("/<slug>/locations/<code>")
def location(slug, code):
    found = services.select(slug, "SELECT * FROM locations WHERE location_code = ?", [code.strip().upper()])
    if not found:
        return render_template("datasets/_location.html", missing=code)
    code = found[0]["location_code"]
    stock = services.select(slug, """SELECT v.*, i.item_id FROM v_stock v JOIN items i USING (sku) WHERE location_code = ?
                                     ORDER BY quantity DESC LIMIT 20""", [code])
    home = services.select(slug, "SELECT sku, sku_name FROM items WHERE home_location = ?", [code])
    log = services.select(slug, """SELECT * FROM v_transactions WHERE transaction_id IN (
                                     SELECT transaction_id FROM (SELECT transaction_id FROM transactions WHERE from_location = ?1 ORDER BY transaction_id DESC LIMIT 12)
                                     UNION SELECT transaction_id FROM (SELECT transaction_id FROM transactions WHERE to_location = ?1 ORDER BY transaction_id DESC LIMIT 12))
                                   ORDER BY transaction_id DESC LIMIT 12""", [code])
    return render_template("datasets/_location.html", l=found[0], stock=stock, home=home, log=log, slug=slug)


# ---------------------------------------------------------------- SQL
@datasets_bp.get("/<slug>/sql")
def sql(slug):
    start = request.args.get("sql") or ("SELECT transaction_type, COUNT(*) AS transactions, SUM(quantity) AS units\n"
                                        "FROM transactions\nGROUP BY transaction_type\nORDER BY transactions DESC")
    views = {name: list(services.select(slug, f"SELECT * FROM {name} LIMIT 1")[0]) for name in schema.VIEWS}
    return render_template("datasets/sql.html", d=services.one(slug), tables=schema.TABLES, views=views, start=start)


@datasets_bp.post("/<slug>/sql/run")
def run(slug):
    text = request.form.get("sql", "")
    result = services.run_sql(slug, text)
    chart = services.chartable(result.data["columns"], result.data["rows"]) if result and not result.data["more"] else None
    return render_template("datasets/_result.html", result=result, chart_data=chart, slug=slug, sql=text, quote=quote)


@datasets_bp.post("/<slug>/sql/csv")
def sql_csv(slug):
    result = services.run_sql(slug, request.form.get("sql", ""), None)
    if not result:
        abort(400, result.message)
    if wants_copy():
        return saved(services.save_copy("result.csv", text=rows_as_csv(result.data)))
    return Response(rows_as_csv(result.data), mimetype="text/csv", headers={"Content-Disposition": 'attachment; filename="result.csv"'})


def rows_as_csv(data):
    import csv
    import io

    buffer = io.StringIO()
    writer = csv.writer(buffer, lineterminator="\n")
    writer.writerow(data["columns"])
    writer.writerows(data["rows"])
    return buffer.getvalue()


# ---------------------------------------------------------------- getting the data out
@datasets_bp.get("/<slug>/connect")
def connect(slug):
    return render_template("datasets/connect.html", d=services.one(slug), base=request.host_url.rstrip("/"))


def wants_copy():
    """The desktop window sends this header. Other sites can't, so they can't make the app write files."""
    return bool(current_app.config.get("DOWNLOADS_DIR") and request.headers.get("X-Save-Copy"))


def saved(path):
    return jsonify(message=f"Saved {path.name} in {path.parent}")


@datasets_bp.get("/<slug>/download/<kind>")
def download(slug, kind):
    path = services.path_of(slug)
    if kind == "sqlite3":
        file, name = path, f"{path.stem}.sqlite3"
    elif kind == "csv.zip":
        file, name = services.export_file(slug, kind, export.write_csv_zip), f"{path.stem}-csv.zip"
    elif kind.endswith(".sql") and kind[:-4] in export.DIALECTS:
        def write(source, target):
            with open(target, "w", encoding="utf-8") as f:
                f.writelines(export.sql_lines(source, kind[:-4]))
        file, name = services.export_file(slug, kind, write), f"{path.stem}-{kind}"
    else:
        abort(404)
    if wants_copy():
        return saved(services.save_copy(name, file))
    return send_file(file, mimetype=None if kind == "csv.zip" else "application/octet-stream", as_attachment=True, download_name=name)
