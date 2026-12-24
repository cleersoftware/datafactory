from flask import abort, current_app, redirect, render_template, request, url_for

from application.responses import htmx
from blueprints.datasets import services
from warehouse import PRESETS, Config, ConfigError
from warehouse.config import CHOICES, LIMITS, ZONES

from . import core_bp


def page(cfg, preset=None, error=None, status=200, plan=None):
    return render_template("core/home.html", cfg=cfg, preset=preset, presets=PRESETS, limits=LIMITS, choices=CHOICES, zones=ZONES,
                           plan=plan or services.preview(cfg), error=error), status


@core_bp.get("/")
def home():
    """The generator. ?preset=small fills in a size, ?like=<slug> copies the settings of a dataset."""
    if request.args.get("like"):
        settings = dict(services.one(request.args["like"])["settings"])
        return page(Config.from_dict(settings))
    preset = request.args.get("preset")
    preset = preset if preset in PRESETS else "medium"
    return page(Config.from_dict({"name": f"{PRESETS[preset]['label']} warehouse", **PRESETS[preset]["settings"]}), preset)


@core_bp.post("/preview")
def preview():
    """Redraw the floor plan while someone changes settings."""
    try:
        cfg = services.read_form(request.form)
    except ConfigError as problem:
        return htmx("core/_problem.html", error=str(problem), trigger={"plan:bad": True})
    return htmx("core/_plan.html", cfg=cfg, plan=services.preview(cfg), zones=ZONES)


@core_bp.post("/make")
def make():
    try:
        cfg = services.read_form(request.form)
    except ConfigError as problem:
        return htmx(toast=str(problem), kind="error", status=422)
    result = services.start(cfg)
    if not result:
        return htmx(toast=result.message, kind="error", status=409)
    return redirect(url_for("datasets_bp.job", job_id=result.data["job"]["id"]), 303)


@core_bp.post("/theme")
def theme():
    choice = request.form.get("theme", "")
    services.theme(choice if choice in ("light", "dark") else "")
    return "", 204


@core_bp.post("/quit")
def quit():
    """Only for the desktop app in browser mode: there is no window to close, so the page offers this."""
    stop = current_app.config.get("QUIT") or abort(404)
    stop()
    return "Data factory has stopped. You can close this tab."
