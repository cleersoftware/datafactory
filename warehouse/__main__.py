"""python -m warehouse make practice.sqlite3 --preset medium --seed 42
   python -m warehouse check practice.sqlite3
   python -m warehouse sql practice.sqlite3 --for postgres > practice.sql"""
import argparse
import sys

from . import PRESETS, Config, ConfigError, generate
from .audit import audit
from .export import DIALECTS, data_dictionary, sql_lines, write_csv_zip


def main(argv=None):
    parser = argparse.ArgumentParser(prog="python -m warehouse", description="Make warehouse datasets without the web app.")
    sub = parser.add_subparsers(dest="command", required=True)
    make = sub.add_parser("make", help="make a dataset")
    make.add_argument("file")
    make.add_argument("--preset", choices=PRESETS, default="medium")
    for name, kind in (("name", str), ("seed", int), ("start-date", str), ("days", int), ("aisles", int), ("bins-per-aisle", int),
                       ("levels", int), ("blocked-pct", float), ("skus", int), ("clients", int), ("orders-per-day", int),
                       ("fill-pct", float), ("growth-pct", float), ("staffing", str), ("mistakes", str)):
        make.add_argument(f"--{name}", type=kind)
    make.add_argument("--messy", action="store_true", default=None, help="leave data-entry problems in the master data")
    check = sub.add_parser("check", help="check that a dataset adds up")
    check.add_argument("file")
    sql = sub.add_parser("sql", help="print a SQL script")
    sql.add_argument("file")
    sql.add_argument("--for", dest="dialect", choices=DIALECTS, default="sqlite")
    csv = sub.add_parser("csv", help="write a zip with one CSV per table")
    csv.add_argument("file")
    csv.add_argument("target")
    sub.add_parser("dictionary", help="print the data dictionary as Markdown")
    args = vars(parser.parse_args(argv))
    command = args.pop("command")

    if command == "make":
        path, preset = args.pop("file"), args.pop("preset")
        settings = {**PRESETS[preset]["settings"], **{k: v for k, v in args.items() if v is not None}}
        try:
            cfg = Config.from_dict(settings)
        except ConfigError as problem:
            parser.error(str(problem))
        show = (lambda share, text: print(f"\r{share:4.0%} {text:<60}", end="", file=sys.stderr)) if sys.stderr.isatty() else None
        generate(cfg, path, show)
        print(f"\nWrote {path}" if show else f"Wrote {path}")
    elif command == "check":
        results = audit(args["file"])
        for name, problems in results:
            print(f"{'ok ' if not problems else 'BAD'}  {name}" + (f" ({problems} problems)" if problems else ""))
        return int(any(p for _, p in results))
    elif command == "sql":
        sys.stdout.writelines(sql_lines(args["file"], args["dialect"]))
    elif command == "csv":
        write_csv_zip(args["file"], args["target"])
    else:
        print(data_dictionary())
    return 0


if __name__ == "__main__":
    sys.exit(main())
