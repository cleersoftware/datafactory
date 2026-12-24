"""Turns a dataset into SQL scripts (SQLite, PostgreSQL, MySQL) or a zip of CSV files."""
import csv
import io
import sqlite3
import zipfile

from . import schema

DIALECTS = {"sqlite": "SQLite", "postgres": "PostgreSQL", "mysql": "MySQL / MariaDB"}
ROWS_PER_INSERT = 500


def open_readonly(path):
    con = sqlite3.connect(f"file:{path}?mode=ro", uri=True, check_same_thread=False)
    con.execute("PRAGMA query_only=1")
    return con


def _literal(value):
    if value is None:
        return "NULL"
    if isinstance(value, (int, float)):
        return repr(value)
    return "'" + str(value).replace("\\", "/").replace("'", "''") + "'"


def sql_lines(path, dialect="sqlite"):
    """Yield a script that builds the whole dataset, a chunk of text at a time."""
    if dialect not in DIALECTS:
        raise ValueError(f"Unknown dialect: {dialect}")
    con = open_readonly(path)
    try:
        info = dict(con.execute("SELECT info_key, info_value FROM dataset_info"))
        title = " ".join(info["name"].split())
        yield f"-- {title}\n-- Made with {info['generator']} for {DIALECTS[dialect]}. All data is made up.\n\n"
        if dialect == "mysql":
            yield "SET NAMES utf8mb4;\nSET FOREIGN_KEY_CHECKS = 0;\nSTART TRANSACTION;\n\n"
        else:
            yield "BEGIN;\n\n"
        for name in schema.LOAD_ORDER:
            table = schema.BY_NAME[name]
            yield schema.create_table_sql(table, dialect) + ";\n\n"
            head = f"INSERT INTO {name} ({', '.join(table.names)}) VALUES\n"
            cursor = con.execute(f"SELECT {', '.join(table.names)} FROM {name}")
            while rows := cursor.fetchmany(ROWS_PER_INSERT):
                yield head + ",\n".join("(" + ", ".join(map(_literal, row)) + ")" for row in rows) + ";\n"
            yield "\n"
        for table in schema.TABLES:
            for sql in schema.index_sql(table):
                yield sql + ";\n"
        for name in schema.VIEWS:
            yield schema.view_sql(name).strip() + ";\n\n"
        yield "COMMIT;\n"
        if dialect == "mysql":
            yield "SET FOREIGN_KEY_CHECKS = 1;\n"
    finally:
        con.close()


def csv_lines(path, sql, params=()):
    """Yield any query as CSV text."""
    con = open_readonly(path)
    try:
        cursor = con.execute(sql, params)
        buffer = io.StringIO()
        writer = csv.writer(buffer, lineterminator="\n")
        writer.writerow([c[0] for c in cursor.description])
        while rows := cursor.fetchmany(2000):
            writer.writerows(rows)
            yield buffer.getvalue()
            buffer.seek(0)
            buffer.truncate()
        yield buffer.getvalue()
    finally:
        con.close()


def write_csv_zip(path, target):
    with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED, compresslevel=5) as z:
        for table in schema.TABLES:
            with z.open(f"{table.name}.csv", "w", force_zip64=True) as f:
                for chunk in csv_lines(path, f"SELECT * FROM {table.name}"):
                    f.write(chunk.encode())
        z.writestr("DATA_DICTIONARY.md", data_dictionary())


def data_dictionary():
    out = ["# Data dictionary\n"]
    for t in schema.TABLES:
        out.append(f"## {t.name}\n\n{t.about}\n\n| Column | Type | Meaning |\n|---|---|---|")
        for c in t.columns:
            note = " Primary key." if schema.PK in c.flags else f" Points to `{c.ref}`." if c.ref else ""
            out.append(f"| `{c.name}` | {'0/1' if c.type == 'BOOL' else c.type} | {c.about}.{note} |".replace("..", "."))
        out.append("")
    out.append("# Views\n")
    out += [f"- `{name}`: {about}" for name, (about, _) in schema.VIEWS.items()]
    return "\n".join(out) + "\n"
