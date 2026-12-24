from flask import flash


class Flash:
    """Flash.ok("Saved") - shown as a toast on the next page."""

    @staticmethod
    def ok(message):
        flash(message, "ok")

    @staticmethod
    def info(message):
        flash(message, "info")

    @staticmethod
    def warning(message):
        flash(message, "warning")

    @staticmethod
    def error(message):
        flash(message, "error")
