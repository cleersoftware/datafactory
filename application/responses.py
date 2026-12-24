import csv
import io
import json
from dataclasses import dataclass, field
from typing import Any

from flask import Response, make_response, redirect, render_template, request, stream_with_context


@dataclass
class Result:
    """What services return: success flag, optional data and a message for the user."""

    success: bool
    data: dict[str, Any] = field(default_factory=dict)
    message: str = ""

    def __bool__(self):
        return self.success


def is_htmx():
    return request.headers.get("HX-Request") == "true"


def redirect_to(url, reload=False):
    """Redirect that works for normal, boosted and HTMX requests alike.

    reload=True forces a full page load for HTMX requests (use it after
    logging in or out so the whole page, including <head>, is fresh).
    """
    if is_htmx() and (reload or request.headers.get("HX-Boosted") != "true"):
        response = make_response("", 204)
        response.headers["HX-Redirect"] = url
        return response
    return redirect(url)


def htmx(template=None, *, trigger=None, toast=None, kind="ok", status=200, **context):
    """Render a fragment (or nothing) and attach HTMX events.

        return htmx("tasks/_row.html", task=task, toast="Saved")
        return htmx(trigger="tasksChanged")
    """
    body = render_template(template, **context) if template else ""
    response = make_response(body, status)

    events = {}
    if isinstance(trigger, str):
        events[trigger] = True
    elif isinstance(trigger, (list, tuple)):
        events.update({name: True for name in trigger})
    elif isinstance(trigger, dict):
        events.update(trigger)
    if toast:
        events["toast"] = {"text": toast, "kind": kind}
    if events:
        response.headers["HX-Trigger"] = json.dumps(events)
    return response


def csv_response(rows, columns, filename="export.csv"):
    """Stream objects or dicts as a CSV download. columns = ["name", "price", ...]."""

    def value(row, name):
        item = row.get(name) if isinstance(row, dict) else getattr(row, name, "")
        text = "" if item is None else str(item)
        # Stop spreadsheet apps from executing cell contents as formulas.
        return "'" + text if text[:1] in ("=", "+", "-", "@") else text

    def generate():
        buffer = io.StringIO()
        writer = csv.writer(buffer)
        writer.writerow(columns)
        for row in rows:
            writer.writerow([value(row, c) for c in columns])
            yield buffer.getvalue()
            buffer.seek(0)
            buffer.truncate(0)
        yield buffer.getvalue()

    return Response(
        stream_with_context(generate()),
        mimetype="text/csv",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )
