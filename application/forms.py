"""Tiny, explicit forms: fields know how to render, coerce and validate themselves.

    form = Form([
        InputField("name", "Name", required=True, max_length=100),
        InputField("price", "Price", type="number", step="any"),
        SelectField("status", "Status", choices=["draft", "live"]),
        CheckboxField("active", "Active"),
    ], obj=product)

    if form.submitted():          # POST + bind request.form + validate
        form.populate(product)    # copy clean values onto the object

Templates: {% from "macros.html" import render_form %} {{ render_form(form) }}
"""
import json
from dataclasses import dataclass, field
from datetime import date, datetime, time
from decimal import Decimal, InvalidOperation
from typing import Any, Callable

from flask import request

from application.validation import valid_email


class ValidationError(ValueError):
    pass


@dataclass
class Field:
    name: str
    label: str = ""
    required: bool = False
    value: Any = None
    help: str = ""
    validators: list[Callable] = field(default_factory=list)
    attrs: dict[str, Any] = field(default_factory=dict)  # extra HTML attributes
    error: str | None = None
    kind = "input"

    def __post_init__(self):
        if not self.label:
            self.label = self.name.replace("_", " ").capitalize()

    @property
    def id(self):
        return f"field-{self.name}"

    def bind(self, form_data):
        self.value = form_data.get(self.name, "")

    def coerce(self, raw):
        return raw if raw not in ("", None) else None

    def validate(self):
        self.error = None
        try:
            value = self.coerce(self.value)
        except (ValidationError, ValueError, TypeError, InvalidOperation) as exc:
            self.error = str(exc) if isinstance(exc, ValidationError) else "Enter a valid value."
            return False
        if self.required and value in (None, "", [], False):
            self.error = "This field is required."
            return False
        for check in self.validators:
            message = check(value) if value not in (None, "") else None
            if message:
                self.error = message
                return False
        self.clean = value
        return True

    @property
    def display_value(self):
        if self.value is None:
            return ""
        if isinstance(self.value, datetime):
            return self.value.strftime("%Y-%m-%dT%H:%M")
        if isinstance(self.value, (dict, list)):
            return json.dumps(self.value, indent=2)
        return self.value


@dataclass
class InputField(Field):
    """<input>. type: text, email, password, number, date, datetime-local, time, url, tel, color, search."""

    type: str = "text"
    min_length: int | None = None
    max_length: int | None = None
    placeholder: str = ""
    step: str | None = None
    autocomplete: str | None = None

    def coerce(self, raw):
        if raw in ("", None):
            return None
        if not isinstance(raw, str):
            return raw
        raw = raw.strip() if self.type != "password" else raw
        if self.min_length and len(raw) < self.min_length:
            raise ValidationError(f"Use at least {self.min_length} characters.")
        if self.max_length and len(raw) > self.max_length:
            raise ValidationError(f"Use at most {self.max_length} characters.")
        if self.type == "number":
            try:
                if self.step in (None, "1"):
                    return int(raw)
                return Decimal(raw) if self.step != "any" else float(raw)
            except (ValueError, InvalidOperation):
                raise ValidationError("Enter a number.")
        if self.type == "email" and not valid_email(raw):
            raise ValidationError("Enter a valid email address.")
        if self.type == "url" and not raw.startswith(("http://", "https://")):
            raise ValidationError("Enter a URL starting with http:// or https://")
        try:
            if self.type == "date":
                return date.fromisoformat(raw)
            if self.type == "datetime-local":
                return datetime.fromisoformat(raw)
            if self.type == "time":
                return time.fromisoformat(raw)
        except ValueError:
            raise ValidationError("Enter a valid date/time.")
        return raw


@dataclass
class TextareaField(Field):
    kind = "textarea"
    rows: int = 4
    max_length: int | None = None
    placeholder: str = ""

    def coerce(self, raw):
        if raw in ("", None):
            return None
        if isinstance(raw, str) and self.max_length and len(raw) > self.max_length:
            raise ValidationError(f"Use at most {self.max_length} characters.")
        return raw


@dataclass
class JsonField(TextareaField):
    def coerce(self, raw):
        if raw in ("", None):
            return None
        if not isinstance(raw, str):
            return raw
        try:
            return json.loads(raw)
        except json.JSONDecodeError:
            raise ValidationError("Enter valid JSON.")


@dataclass
class SelectField(Field):
    """choices: ["a", "b"] or [("value", "Label"), ...]. Use multiple=True for many."""

    kind = "select"
    choices: list = field(default_factory=list)
    multiple: bool = False
    blank: str = "—"

    @property
    def options(self):
        return [(str(c[0]), str(c[1])) if isinstance(c, (tuple, list)) else (str(c), str(c)) for c in self.choices]

    def bind(self, form_data):
        self.value = form_data.getlist(self.name) if self.multiple else form_data.get(self.name, "")

    def is_selected(self, value):
        if self.multiple:
            return value in [str(v) for v in (self.value or [])]
        return value == ("" if self.value is None else str(self.value))

    def coerce(self, raw):
        allowed = {value for value, _ in self.options}
        if self.multiple:
            values = [v for v in (raw or []) if v != ""]
            if any(v not in allowed for v in values):
                raise ValidationError("Pick from the list.")
            return values
        if raw in ("", None):
            return None
        if str(raw) not in allowed:
            raise ValidationError("Pick from the list.")
        return raw


@dataclass
class CheckboxField(Field):
    kind = "checkbox"

    def bind(self, form_data):
        self.value = form_data.get(self.name) in ("1", "true", "on", "yes")

    def coerce(self, raw):
        return bool(raw)


@dataclass
class HiddenField(Field):
    kind = "hidden"


@dataclass
class FileField(Field):
    """Gives you a werkzeug FileStorage (or None). Set the form's enctype for you."""

    kind = "file"
    accept: str = ""

    def bind(self, form_data):
        upload = request.files.get(self.name)
        self.value = upload if upload and upload.filename else None

    def coerce(self, raw):
        return raw


class Form:
    def __init__(self, fields, obj=None, submit="Save"):
        self.fields = list(fields)
        self.submit = submit
        self.error = None  # form-wide message
        if obj is not None:
            for f in self.fields:
                if hasattr(obj, f.name) and not isinstance(f, FileField):
                    f.value = getattr(obj, f.name)

    def __getitem__(self, name):
        for f in self.fields:
            if f.name == name:
                return f
        raise KeyError(name)

    def __iter__(self):
        return iter(self.fields)

    @property
    def multipart(self):
        return any(isinstance(f, FileField) for f in self.fields)

    def bind(self, form_data=None):
        form_data = request.form if form_data is None else form_data
        for f in self.fields:
            f.bind(form_data)
        return self

    def validate(self):
        return all([f.validate() for f in self.fields])  # list: validate every field

    def submitted(self):
        """True when this is a POST and every field is valid."""
        return request.method == "POST" and self.bind().validate()

    @property
    def data(self):
        return {f.name: getattr(f, "clean", None) for f in self.fields}

    @property
    def errors(self):
        return {f.name: f.error for f in self.fields if f.error}

    def populate(self, obj, exclude=()):
        for name, value in self.data.items():
            if name not in exclude and not isinstance(self[name], FileField):
                setattr(obj, name, value)
        return obj


# ---- reusable validators: return an error message or None ------------------ #
def unique(model, column, instance=None, message="This value is already taken."):
    """validators=[unique(Product, "slug", product)]"""

    def check(value):
        query = model.query.filter(getattr(model, column) == value)
        if instance is not None and getattr(instance, "id", None):
            query = query.filter(model.id != instance.id)
        return message if query.first() else None

    return check


def min_value(minimum):
    return lambda v: f"Must be at least {minimum}." if v < minimum else None


def max_value(maximum):
    return lambda v: f"Must be at most {maximum}." if v > maximum else None
