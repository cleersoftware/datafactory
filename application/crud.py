"""Small helpers the generated CRUD modules use. Use them in your own code too."""
from flask import current_app
from sqlalchemy.exc import IntegrityError, SQLAlchemyError

from db import db


def choices_for(model, label=str, order_by=None):
    """[(id, label), ...] for a <select>, e.g. choices_for(Category)."""
    query = model.query
    if order_by is not None:
        query = query.order_by(order_by)
    return [(str(row.id), label(row)) for row in query.limit(1000).all()]


def save(obj):
    """Add + commit. Returns (ok, message)."""
    try:
        db.session.add(obj)
        db.session.commit()
        return True, ""
    except IntegrityError:
        db.session.rollback()
        return False, "That conflicts with an existing record (duplicate or missing link)."
    except SQLAlchemyError:
        db.session.rollback()
        current_app.logger.exception("save failed")
        return False, "Could not save. Please try again."


def remove(obj):
    """Delete + commit. Returns (ok, message)."""
    try:
        db.session.delete(obj)
        db.session.commit()
        return True, ""
    except IntegrityError:
        db.session.rollback()
        return False, "Can't delete this: other records still depend on it."
    except SQLAlchemyError:
        db.session.rollback()
        current_app.logger.exception("delete failed")
        return False, "Could not delete. Please try again."


def reorder(model, ids, field="position", **changes):
    """Persist a drag-and-drop order. ids = request.form.getlist("id").

    Extra keyword arguments are applied to every row, e.g. status="done"
    when a card is dropped into the "done" column.
    """
    rows = {row.id: row for row in model.query.filter(model.id.in_(ids)).all()}
    for index, item_id in enumerate(ids):
        row = rows.get(item_id)
        if row is None:
            continue
        setattr(row, field, index)
        for key, value in changes.items():
            setattr(row, key, value)
    db.session.commit()
