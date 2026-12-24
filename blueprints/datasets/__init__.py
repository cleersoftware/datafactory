from flask import Blueprint, current_app

datasets_bp = Blueprint("datasets_bp", __name__)


@datasets_bp.app_context_processor
def shared():
    """What the menu needs on every page."""
    from . import services

    return {"job_running": services.running_job(), "theme": services.theme(),
            "can_quit": bool(current_app.config.get("QUIT"))}
