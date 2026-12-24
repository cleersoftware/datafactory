"""Finds every blueprint in blueprints/ and registers it. Nothing to wire up by hand.

blueprints/core is mounted at "/", everything else at "/<folder name>"
unless the Blueprint sets its own url_prefix.
"""
import importlib
from pathlib import Path

from flask import Blueprint

from application.extensions import limit_api_blueprint


def register(app):
    root = Path(app.root_path) / "blueprints"
    for folder in sorted(p for p in root.iterdir() if (p / "__init__.py").exists()):
        package = importlib.import_module(f"blueprints.{folder.name}")
        for file in sorted(folder.glob("*.py")):
            if file.stem != "__init__":
                importlib.import_module(f"blueprints.{folder.name}.{file.stem}")

        for value in vars(package).values():
            if isinstance(value, Blueprint):
                prefix = value.url_prefix
                if prefix is None:
                    prefix = "" if folder.name == "core" else f"/{folder.name}"
                if (prefix or "").startswith("/api"):
                    limit_api_blueprint(value)  # API_RATELIMIT per token
                app.register_blueprint(value, url_prefix=prefix)
