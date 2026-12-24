"""Terminal admin. Run through `lombik <command>` (or `flask <command>`).

    lombik superuser                 create an owner account
    lombik users                     list users
    lombik users role ann@x.com admin
    lombik users status ann@x.com inactive
    lombik users password ann@x.com  set a new password
    lombik users token ann@x.com     create a personal API token
    lombik users purge               remove accounts whose deletion grace period ended
    lombik stats                     rows per table, users, recent errors
    lombik errors [-n 20]            recent errors      lombik errors show <id>
    lombik errors clear              delete all stored errors
    lombik seed products 50          insert fake rows for trying things out
"""
import random
import string
from datetime import date, datetime, time, timedelta
from decimal import Decimal

import click
from sqlalchemy import func, inspect

from application.constants import USER_ROLES, USER_STATUSES
from application.utils import ensure_tz_aware, utc_now
from db import db


def _table(rows, headers):
    rows = [["" if v is None else str(v) for v in row] for row in rows]
    widths = [max([len(h)] + [len(r[i]) for r in rows]) for i, h in enumerate(headers)]
    line = "  ".join(h.ljust(w) for h, w in zip(headers, widths))
    click.echo(click.style(line, bold=True))
    for row in rows:
        click.echo("  ".join(v.ljust(w) for v, w in zip(row, widths)))
    if not rows:
        click.echo("(none)")


def _find_user(email):
    from models import User

    user = User.query.filter_by(email=email.strip().lower()).first()
    if not user:
        raise click.ClickException(f"No user with email {email}")
    return user


def _ask_password():
    from application.validation import password_problem

    while True:
        password = click.prompt("Password", hide_input=True, confirmation_prompt=True)
        problem = password_problem(password)
        if not problem:
            return password
        click.echo(problem)


def register(app):
    @app.cli.command("superuser")
    @click.option("--email", prompt=True)
    @click.option("--username", prompt=True)
    def superuser(email, username):
        """Create a superuser account."""
        from application.auth import create_user

        result = create_user(username, email, _ask_password(), role="superuser")
        if not result:
            raise click.ClickException(result.message)
        click.echo(click.style(f"Superuser {result.data['user'].email} created.", fg="green"))

    @app.cli.group("users", invoke_without_command=True)
    @click.pass_context
    def users(ctx):
        """List and manage users."""
        if ctx.invoked_subcommand:
            return
        from models import User

        rows = [(u.email, u.username, u.role, u.status, (u.last_seen or u.created_at).date())
                for u in User.query.order_by(User.created_at).all()]
        _table(rows, ["email", "username", "role", "status", "last seen"])

    @users.command("role")
    @click.argument("email")
    @click.argument("role", type=click.Choice(USER_ROLES))
    def users_role(email, role):
        user = _find_user(email)
        user.role = role
        db.session.commit()
        click.echo(f"{user.email} is now {role}.")

    @users.command("status")
    @click.argument("email")
    @click.argument("status", type=click.Choice(USER_STATUSES))
    def users_status(email, status):
        user = _find_user(email)
        user.status = status
        user.locked_until = None
        db.session.commit()
        click.echo(f"{user.email} is now {status}.")

    @users.command("password")
    @click.argument("email")
    def users_password(email):
        from application.security import hash_password

        user = _find_user(email)
        user.password_hash = hash_password(_ask_password())
        user.locked_until = None
        user.failed_login_attempts = 0
        db.session.commit()
        click.echo(f"Password updated for {user.email}. Their other sessions are logged out.")

    @users.command("token")
    @click.argument("email")
    @click.option("--revoke", is_flag=True, help="Remove the token instead of creating one.")
    def users_token(email, revoke):
        """Create (or revoke) a personal API token. It is shown once."""
        from application.api import issue_token, revoke_token

        user = _find_user(email)
        if revoke:
            revoke_token(user)
            click.echo(f"API token revoked for {user.email}.")
            return
        token = issue_token(user)
        click.echo(f"API token for {user.email} (shown once, keep it secret):\n\n  {token}\n")
        click.echo("Use it as:  Authorization: Bearer <token>")

    @users.command("purge")
    def users_purge():
        """Permanently remove deleted accounts whose grace period ended."""
        from models import User

        now = utc_now()
        doomed = [u for u in User.query.filter_by(status="deleted").all()
                  if u.delete_at and ensure_tz_aware(u.delete_at) <= now]
        for user in doomed:
            db.session.delete(user)
        db.session.commit()
        click.echo(f"Purged {len(doomed)} account(s).")

    @app.cli.command("stats")
    def stats():
        """Overview: rows per table, users by role, recent errors."""
        from models import Error, User

        click.echo(click.style("Tables", fg="cyan", bold=True))
        rows = []
        for mapper in sorted(db.Model.registry.mappers, key=lambda m: m.class_.__name__):
            model = mapper.class_
            if getattr(model, "__table__", None) is not None:
                rows.append((model.__name__, model.__table__.name, db.session.query(func.count()).select_from(model).scalar()))
        _table(rows, ["model", "table", "rows"])

        click.echo(click.style("\nUsers", fg="cyan", bold=True))
        by_role = db.session.query(User.role, User.status, func.count()).group_by(User.role, User.status).all()
        _table(by_role, ["role", "status", "count"])
        week = utc_now() - timedelta(days=7)
        click.echo(f"active in the last 7 days: {User.query.filter(User.last_seen >= week).count()}")

        click.echo(click.style("\nErrors", fg="cyan", bold=True))
        day = utc_now() - timedelta(days=1)
        click.echo(f"last 24h: {Error.query.filter(Error.created_at >= day).count()}   "
                   f"last 7d: {Error.query.filter(Error.created_at >= week).count()}   "
                   f"total: {Error.query.count()}")

    @app.cli.group("errors", invoke_without_command=True)
    @click.option("-n", "--limit", default=20, show_default=True)
    @click.pass_context
    def errors(ctx, limit):
        """Show recent unhandled errors."""
        if ctx.invoked_subcommand:
            return
        from models import Error

        rows = [(e.id[:8], e.created_at.strftime("%Y-%m-%d %H:%M"), e.method, e.path, e.exception_type,
                 (e.message or "")[:60])
                for e in Error.query.order_by(Error.created_at.desc()).limit(limit).all()]
        _table(rows, ["id", "when", "method", "path", "type", "message"])

    @errors.command("show")
    @click.argument("error_id")
    def errors_show(error_id):
        from models import Error

        error = Error.query.filter(Error.id.startswith(error_id)).first()
        if not error:
            raise click.ClickException("No such error.")
        click.echo(f"{error.created_at}  {error.method} {error.path}  user={error.user_id}  ip={error.ip}\n")
        click.echo(error.traceback)

    @errors.command("clear")
    def errors_clear():
        from models import Error

        count = Error.query.delete()
        db.session.commit()
        click.echo(f"Deleted {count} error record(s).")

    @app.cli.command("seed")
    @click.argument("name")
    @click.argument("count", default=20)
    def seed(name, count):
        """Insert COUNT fake rows into a model (by class or table name)."""
        model = _model_by_name(name)
        if model is None:
            raise click.ClickException(f"No model called {name}")
        created = 0
        for _ in range(count):
            row = model()
            for column in inspect(model).columns:
                if column.primary_key or column.name in ("created_at", "updated_at"):
                    continue
                value = _fake(column)
                if value is not _SKIP:
                    setattr(row, column.key, value)
            db.session.add(row)
            try:
                db.session.commit()
                created += 1
            except Exception as exc:
                db.session.rollback()
                raise click.ClickException(f"Could not insert a row: {exc.__class__.__name__}: {exc}")
        click.echo(f"Inserted {created} {model.__name__} row(s).")


def _model_by_name(name):
    lowered = name.lower()
    for mapper in db.Model.registry.mappers:
        model = mapper.class_
        table = getattr(model, "__tablename__", "")
        if lowered in (model.__name__.lower(), table, table.rstrip("s")):
            return model
    return None


_SKIP = object()
_WORDS = ("alpha bravo cedar delta ember falcon granite harbor indigo juniper kestrel lumen "
          "meadow nimbus orchid pepper quartz river saffron timber umber violet willow yarrow zephyr").split()


def _words(n):
    return " ".join(random.choice(_WORDS) for _ in range(n))


def _fake(column):
    from sqlalchemy import JSON, BigInteger, Boolean, Date, DateTime, Float, Integer, Numeric, String, Text, Time

    if column.foreign_keys:
        target = next(iter(column.foreign_keys)).column.table
        ids = [r[0] for r in db.session.execute(target.select().with_only_columns(target.c.id).limit(500))]
        if ids:
            return random.choice(ids)
        return None if column.nullable else _SKIP

    choices = column.info.get("choices")
    if choices:
        return random.choice(list(choices))

    name, kind = column.name.lower(), column.type
    unique = column.unique
    tag = "".join(random.choices(string.ascii_lowercase + string.digits, k=6))

    if isinstance(kind, Boolean):
        return random.random() < 0.5
    if isinstance(kind, (Integer, BigInteger)):
        return random.randint(0, 1000)
    if isinstance(kind, (Float, Numeric)):
        value = round(random.uniform(1, 1000), 2)
        return Decimal(str(value)) if isinstance(kind, Numeric) and kind.asdecimal and not isinstance(kind, Float) else value
    if isinstance(kind, DateTime):
        return utc_now() - timedelta(minutes=random.randint(0, 60 * 24 * 90))
    if isinstance(kind, Date):
        return date.today() - timedelta(days=random.randint(0, 365))
    if isinstance(kind, Time):
        return time(random.randint(0, 23), random.choice((0, 15, 30, 45)))
    if isinstance(kind, JSON):
        return {"note": _words(2)}
    if isinstance(kind, Text):
        return (_words(12) + ".").capitalize()
    if isinstance(kind, String):
        length = kind.length or 255
        if "email" in name:
            value = f"{random.choice(_WORDS)}.{tag}@example.com"
        elif "url" in name or "website" in name:
            value = f"https://example.com/{tag}"
        elif "phone" in name:
            value = "+1 555 " + "".join(random.choices(string.digits, k=7))
        elif "slug" in name or unique:
            value = f"{random.choice(_WORDS)}-{tag}"
        elif "color" in name or "colour" in name:
            value = "#" + "".join(random.choices("0123456789abcdef", k=6))
        else:
            value = _words(2).title()
        return value[:length]
    return None if column.nullable else _SKIP
