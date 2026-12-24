from flask import Flask
from dotenv import load_dotenv

load_dotenv()

import config  # noqa: E402
import models  # noqa: E402,F401  (registers every model with SQLAlchemy)
from application import commands, errors, extensions, filters, hooks, modules  # noqa: E402


def create_app(env=None, **overrides):
    """create_app("test", RATELIMIT_ENABLED=True): any setting can be overridden, handy in tests."""
    app = Flask(__name__)
    config.load(app, env)
    app.config.update(overrides)

    extensions.register(app)
    hooks.register(app)
    errors.register(app)
    filters.register(app)
    commands.register(app)
    modules.register(app)
    prepare(app)

    return app


def prepare(app):
    """First start: make the folders and the app's own small database, so there is nothing to set up."""
    from pathlib import Path

    from sqlalchemy import inspect

    from db import db

    if app.testing:
        return
    Path(app.config["DATASETS_DIR"]).mkdir(parents=True, exist_ok=True)
    if app.config["ENV_NAME"] == "development":
        with app.app_context():
            if not inspect(db.engine).has_table("users"):
                from flask_migrate import upgrade

                upgrade(directory=str(Path(app.root_path) / "migrations"))


app = create_app()
