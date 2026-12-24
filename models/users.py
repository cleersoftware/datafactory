from db import db, Model


class User(Model):
    __tablename__ = "users"

    username = db.Column(db.String(100), unique=True, nullable=False)
    email = db.Column(db.String(255), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(50), nullable=False, default="user")
    status = db.Column(db.String(50), nullable=False, default="active")
    timezone = db.Column(db.String(64), nullable=False, default="UTC")

    last_seen = db.Column(db.DateTime(timezone=True))
    failed_login_attempts = db.Column(db.Integer, nullable=False, default=0)
    locked_until = db.Column(db.DateTime(timezone=True))
    reset_token_hash = db.Column(db.String(64))
    reset_token_expires_at = db.Column(db.DateTime(timezone=True))
    delete_at = db.Column(db.DateTime(timezone=True))
    api_token_hash = db.Column(db.String(64), unique=True, index=True)

    # <LOMBIK:COLUMNS>
    # </LOMBIK:COLUMNS>

    # <LOMBIK:RELATIONSHIPS>
    # </LOMBIK:RELATIONSHIPS>

    @property
    def is_admin(self):
        return self.role in ("admin", "superuser")

    def __str__(self):
        return self.username
