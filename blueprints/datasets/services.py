"""Finding, making and querying datasets. pages.py and the API both use this."""
import json
import re
import shutil
import sqlite3
import threading
import time
import uuid
from pathlib import Path

from flask import abort, current_app

from application.responses import Result
from warehouse import Config, generate, schema
from warehouse import questions as bank
from warehouse.layout import plan_aisles

SHOWN_ROWS = 1000          # rows shown on the SQL page. Downloads have them all.
RESERVED = {"latest", "datasets"}


# ---------------------------------------------------------------- the files
def folder():
    return Path(current_app.config["DATASETS_DIR"])


def slug_for(name):
    base = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")[:40] or "warehouse"
    slug, n = base, 2
    while slug in RESERVED or (folder() / f"{slug}.sqlite3").exists():
        slug, n = f"{base}-{n}", n + 1
    return slug


def path_of(slug):
    """The file of a dataset, or a 404. `latest` is the newest one."""
    if slug == "latest":
        newest = max(folder().glob("*.sqlite3"), key=lambda p: p.stat().st_mtime, default=None)
        if not newest:
            abort(404, "There is no dataset yet. Make one first.")
        return newest
    if not re.fullmatch(r"[a-z0-9-]{1,60}", slug):
        abort(404)
    path = folder() / f"{slug}.sqlite3"
    if not path.is_file():
        abort(404, "That dataset doesn't exist. It may have been deleted.")
    return path


def connect(path):
    """A connection that can read this one file and do nothing else."""
    con = sqlite3.connect(f"file:{path.as_posix()}?mode=ro", uri=True)
    con.execute("PRAGMA query_only=1")
    con.execute("PRAGMA cache_size=-32000")
    if hasattr(con, "setlimit"):
        con.setlimit(sqlite3.SQLITE_LIMIT_LENGTH, 20_000_000)
    con.set_authorizer(_only_reading)
    return con


def _only_reading(action, first, second, database, trigger):
    if action in (sqlite3.SQLITE_SELECT, sqlite3.SQLITE_READ, sqlite3.SQLITE_RECURSIVE):
        return sqlite3.SQLITE_OK
    if action == sqlite3.SQLITE_FUNCTION and second != "load_extension":
        return sqlite3.SQLITE_OK
    if action == sqlite3.SQLITE_PRAGMA and first in ("table_info", "index_list", "foreign_key_list", "table_list"):
        return sqlite3.SQLITE_OK
    return sqlite3.SQLITE_DENY


def info(path):
    """Everything dataset_info says, with row counts and settings unpacked."""
    try:
        con = connect(path)
        try:
            raw = dict(con.execute("SELECT info_key, info_value FROM dataset_info"))
        finally:
            con.close()
        return {
            "slug": path.stem, "name": raw["name"], "first_day": raw["first_day"], "last_moment": raw["last_moment"],
            "created_at": raw["created_at"], "settings": json.loads(raw["settings"]), "size": path.stat().st_size, "path": str(path),
            "rows": {k[5:]: int(v) for k, v in raw.items() if k.startswith("rows.")},
        }
    except (sqlite3.Error, KeyError, ValueError):
        return None                                              # not one of ours


def all_datasets():
    files = sorted(folder().glob("*.sqlite3"), key=lambda p: p.stat().st_mtime, reverse=True)
    return [i for i in map(info, files) if i]


def one(slug):
    found = info(path_of(slug))
    if not found:
        abort(404, "That file is not a Data factory dataset.")
    return found


def delete(slug):
    path = path_of(slug)
    path.unlink()
    shutil.rmtree(folder() / ".exports" / path.stem, ignore_errors=True)
    progress_file(path.stem).unlink(missing_ok=True)


def select(slug, sql, params=()):
    """Rows as dicts, for the app's own queries."""
    con = connect(path_of(slug))
    try:
        con.row_factory = sqlite3.Row
        return [dict(r) for r in con.execute(sql, params)]
    finally:
        con.close()


def export_file(slug, kind, writer):
    """Make an export once and keep it until the dataset changes."""
    source = path_of(slug)
    target = folder() / ".exports" / source.stem / kind
    if not target.exists() or target.stat().st_mtime < source.stat().st_mtime:
        target.parent.mkdir(parents=True, exist_ok=True)
        part = target.with_name(f"{target.name}.{uuid.uuid4().hex[:6]}.part")
        try:
            writer(source, part)
            part.replace(target)
        finally:
            part.unlink(missing_ok=True)
    return target


# ---------------------------------------------------------------- questions
QUESTIONS_FILE = "questions-1.json"     # raise the number when questions.py changes, so old lists are made again


def write_questions(source, target):
    con = sqlite3.connect(f"file:{source.as_posix()}?mode=ro", uri=True)
    try:
        settings = json.loads(con.execute("SELECT info_value FROM dataset_info WHERE info_key = 'settings'").fetchone()[0])
        target.write_text(json.dumps(bank.make(con, settings["seed"], settings.get("messy", False))), encoding="utf-8")
    finally:
        con.close()


def questions(slug):
    """The questions of a dataset. Made on the first visit, then kept."""
    return json.loads(export_file(slug, QUESTIONS_FILE, write_questions).read_text(encoding="utf-8"))


def progress_file(slug):
    return Path(current_app.config["SETTINGS_DIR"]) / "progress" / f"{slug}.json"


def progress(slug):
    """What has been answered: {question id: {tries, solved, given}}. Starts over when the dataset is a new one."""
    try:
        saved = json.loads(progress_file(slug).read_text(encoding="utf-8"))
        return saved["answers"] if saved["made"] == one(slug)["created_at"] else {}
    except (OSError, ValueError, KeyError):
        return {}


def save_progress(slug, answers):
    file = progress_file(slug)
    file.parent.mkdir(parents=True, exist_ok=True)
    part = file.with_suffix(".part")
    part.write_text(json.dumps({"made": one(slug)["created_at"], "answers": answers}), encoding="utf-8")
    part.replace(file)


def check_answer(slug, question, given):
    """Compare with the real answer, which is worked out now, from the data. Returns the entry for progress()."""
    con = connect(path_of(slug))
    try:
        row = con.execute(question["sql"]).fetchone()            # not as a dict: two columns may share a name
    finally:
        con.close()
    marks = [bank.right(f["kind"], g, a) for f, g, a in zip(question["fields"], given, row)]
    with lock:
        answers = progress(slug)
        entry = answers.get(question["id"], {"tries": 0, "solved": False})
        if not entry["solved"]:
            entry = {"tries": entry["tries"] + 1, "solved": all(marks), "given": given, "marks": marks}
            answers[question["id"]] = entry
            save_progress(slug, answers)
    return entry


def theme(choice=None):
    """The theme picked with the button: light, dark or None for the computer's own. Pass a choice to keep it."""
    file = Path(current_app.config["SETTINGS_DIR"]) / "theme"
    if choice is not None:
        file.write_text(choice, encoding="utf-8")
    try:
        saved = file.read_text(encoding="utf-8").strip()
    except OSError:
        return None
    return saved if saved in ("light", "dark") else None


def save_copy(name, source=None, text=None):
    """Put a file in the Downloads folder, never over an existing one. Used by the desktop window, which can't download."""
    for place in (Path(current_app.config["DOWNLOADS_DIR"]), folder().parent / "Downloads"):
        try:
            place.mkdir(parents=True, exist_ok=True)
            stem, dot, ending = name.partition(".")
            target, n = place / name, 2
            while target.exists():
                target, n = place / f"{stem} ({n}){dot}{ending}", n + 1
            if source:
                shutil.copyfile(source, target)
            else:
                target.write_text(text, encoding="utf-8", newline="")
            return target
        except OSError:                                          # no access to Downloads: keep it with the datasets
            continue
    abort(500, "The file could not be saved. Is the disk full?")


# ---------------------------------------------------------------- settings and preview
def estimate(cfg):
    """Rough size of the result, from measured runs."""
    transactions = cfg.days * cfg.orders_per_day * 7.1 * (1 + cfg.growth_pct / 200)
    return {"transactions": int(round(transactions, -3 if transactions > 20000 else -2)), "megabytes": max(1, round(transactions * 235 / 1e6)),
            "seconds": max(1, round(transactions / 22000))}


def read_form(form):
    """Settings from the page. Raises ConfigError with a message for the user."""
    data = {k: form.get(k, "").strip() for k in ("name", "seed", "start_date", "days", "aisles", "bins_per_aisle", "levels", "blocked_pct",
                                                 "skus", "clients", "orders_per_day", "fill_pct", "growth_pct", "staffing", "mistakes")}
    for key in ("irregular_aisles", "seasonality", "messy"):
        data[key] = bool(form.get(key))
    cfg = Config.from_dict(data)
    automatic = plan_aisles(cfg)
    if form.get("plan_for") == plan_key(cfg):                    # the aisle table still belongs to these settings
        numbers = range(1, cfg.aisles + 1)
        plan = [{"zone": form.get(f"a{n}_zone"), "first_bin": form.get(f"a{n}_first"), "last_bin": form.get(f"a{n}_last"),
                 "levels": form.get(f"a{n}_levels"), "is_open": bool(form.get(f"a{n}_open"))} for n in numbers]
        checked = Config.from_dict({**data, "aisle_plan": plan})
        if [dict(a, aisle=n) for n, a in enumerate(checked.aisle_plan, 1)] != automatic:
            return checked
    return cfg


def plan_key(cfg):
    """The settings that shape the automatic layout. When they change, hand-made aisles start over."""
    return f"{cfg.aisles}/{cfg.bins_per_aisle}/{cfg.levels}/{int(cfg.irregular_aisles)}/{cfg.seed}"


def preview(cfg):
    """Everything the live floor plan needs."""
    aisles = plan_aisles(cfg)
    last = max(a["last_bin"] for a in aisles)
    for a in aisles:
        a["locations"] = (a["last_bin"] - a["first_bin"] + 1) * a["levels"]
    # Every SKU needs its own pick location: any level in shelving, only the floor level elsewhere.
    picks = {zone: sum((a["last_bin"] - a["first_bin"] + 1) * (a["levels"] if zone == "SHELVING" else 1)
                       for a in aisles if a["is_open"] and a["zone"] == zone) * (1 - cfg.blocked_pct / 100) for zone in ("SHELVING", "PALLET")}
    room = int((picks["SHELVING"] + picks["PALLET"]) * .85)
    return {"room": room if cfg.skus > room else 0, "aisles": aisles, "last": last, "key": plan_key(cfg), "changed": bool(cfg.aisle_plan),
            "locations": sum(a["locations"] for a in aisles), "open": sum(a["is_open"] for a in aisles), "estimate": estimate(cfg)}


# ---------------------------------------------------------------- making a dataset
class Stopped(Exception):
    pass


jobs, lock = {}, threading.Lock()


def running_job():
    return next((j for j in jobs.values() if j["state"] == "running"), None)


def start(cfg):
    """Make a dataset in the background. One at a time: it uses a full processor core."""
    with lock:
        busy = running_job()
        if busy:
            return Result(False, {"job": busy}, "Another dataset is still being made. Wait for it or stop it first.")
        job = {"id": uuid.uuid4().hex, "state": "running", "share": 0.0, "text": "Starting", "name": cfg.name,
               "slug": slug_for(cfg.name), "stop": False, "started": time.time(), "error": ""}
        for old in [k for k, j in jobs.items() if j["state"] != "running"][:-20]:
            del jobs[old]
        jobs[job["id"]] = job
    target, logger = folder() / f"{job['slug']}.sqlite3", current_app.logger
    folder().mkdir(parents=True, exist_ok=True)

    def report(share, text):
        if job["stop"]:
            raise Stopped
        job.update(share=share, text=text)

    def work():
        try:
            generate(cfg, target, report)
            job["text"] = "Writing the questions"
            try:
                ready = target.parent / ".exports" / target.stem / QUESTIONS_FILE
                ready.parent.mkdir(parents=True, exist_ok=True)
                write_questions(target, ready)
            except (OSError, sqlite3.Error):
                logger.exception("Questions will be made on the first visit instead")
            job.update(state="done", share=1)
        except Stopped:
            job.update(state="stopped")
        except ValueError as problem:
            job.update(state="failed", error=str(problem))
        except OSError as problem:
            job.update(state="failed", error=f"Could not write the file: {problem.strerror or problem}")
        except Exception:
            logger.exception("Making a dataset failed")
            job.update(state="failed", error="Something unexpected went wrong. The details are in the terminal.")

    threading.Thread(target=work, daemon=True, name="make-dataset").start()
    return Result(True, {"job": job})


# ---------------------------------------------------------------- running someone's SQL
def run_sql(slug, sql, limit=SHOWN_ROWS):
    """Run one read-only statement. Returns a Result with columns, rows, seconds and `more`."""
    sql = (sql or "").strip().rstrip(";").strip()
    if not sql:
        return Result(False, message="Write a query first.")
    seconds = current_app.config["SQL_SECONDS"]
    con, begin = connect(path_of(slug)), time.perf_counter()
    con.set_progress_handler(lambda: time.perf_counter() - begin > seconds, 20000)
    try:
        cursor = con.execute(sql)
        if cursor.description is None:
            return Result(False, message="That statement returns nothing. Start with SELECT or WITH.")
        rows = cursor.fetchmany(limit + 1) if limit else cursor.fetchall()
        return Result(True, {"columns": [c[0] for c in cursor.description], "rows": rows[:limit] if limit else rows,
                             "more": bool(limit and len(rows) > limit), "seconds": time.perf_counter() - begin})
    except sqlite3.OperationalError as problem:
        if "interrupted" in str(problem):
            return Result(False, message=f"Stopped after {seconds} seconds. Add a filter or a LIMIT, or run it on the downloaded file.")
        return Result(False, message=explain(problem))
    except (sqlite3.Error, sqlite3.Warning, ValueError, OverflowError, MemoryError) as problem:
        return Result(False, message=explain(problem))
    finally:
        con.close()


def explain(problem):
    text = str(problem)
    if "not authorized" in text or "prohibited" in text:
        return "Only reading is allowed here. Download the file to change data."
    if "one statement at a time" in text:
        return "Run one statement at a time."
    missing = re.match(r"no such (column|table): (\S+)", text)
    if missing:
        import difflib

        kind, name = missing.groups()
        known = list(schema.BY_NAME) + list(schema.VIEWS) if kind == "table" else sorted({c.name for t in schema.TABLES for c in t.columns})
        close = difflib.get_close_matches(name.split(".")[-1].strip("\"'"), known, 1, .6)
        return f"There is no {kind} called {name}." + (f" Did you mean {close[0]}?" if close else "")
    return f"SQLite says: {text}"


def chartable(columns, rows):
    """If a result is a label plus numbers, the data for a chart. Otherwise None."""
    if not 2 <= len(rows) <= 60 or not 2 <= len(columns) <= 4:
        return None
    if len({r[0] for r in rows}) < len(rows) or any(r[0] is None for r in rows):
        return None
    numeric = [i for i in range(1, len(columns)) if all(isinstance(r[i], (int, float)) or r[i] is None for r in rows)]
    if not numeric:
        return None
    top = {i: max(abs(r[i] or 0) for r in rows) for i in numeric}
    keep = [i for i in numeric if top[i] and .1 < top[i] / (top[numeric[0]] or 1) < 10] or numeric[:1]   # one axis: only similar sizes together
    first = str(rows[0][0])
    kind = "line" if len(rows) > 7 and re.match(r"\d{4}-\d\d", first) else "bar"
    data = {columns[i]: {str(r[0]): r[i] or 0 for r in rows} for i in keep}
    return {"kind": kind, "data": data if len(keep) > 1 else data[columns[keep[0]]], "title": ", ".join(columns[i] for i in keep)}
