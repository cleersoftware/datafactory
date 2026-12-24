from db import db, Model


class Error(Model):
    """Unhandled exceptions, stored so `lombik errors` can show them."""

    __tablename__ = "errors"

    exception_type = db.Column(db.String(200))
    message = db.Column(db.Text)
    traceback = db.Column(db.Text)
    method = db.Column(db.String(10))
    path = db.Column(db.String(500))
    endpoint = db.Column(db.String(200))
    user_id = db.Column(db.String(36), index=True)
    ip = db.Column(db.String(100))
    user_agent = db.Column(db.String(500))

    def __str__(self):
        return f"{self.exception_type}: {self.message}"
