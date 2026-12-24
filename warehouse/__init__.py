"""The warehouse simulator. Works on its own, without the web app:

    from warehouse import Config, generate
    generate(Config(days=30, orders_per_day=100).checked(), "practice.sqlite3")
"""
from .config import PRESETS, Config, ConfigError
from .simulate import VERSION, generate

__all__ = ["Config", "ConfigError", "PRESETS", "VERSION", "generate"]
