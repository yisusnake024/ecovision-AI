"""Modelo de usuario compatible con Flask-Login."""
from datetime import datetime
from typing import Optional

from flask_login import UserMixin


class User(UserMixin):
    def __init__(
        self,
        id: str,
        email: str,
        nombre: str = "",
        fecha_registro: Optional[datetime] = None,
    ):
        self.id = id
        self.email = email
        self.nombre = nombre or email.split("@")[0]
        self.fecha_registro = fecha_registro or datetime.utcnow()

    def get_id(self):
        return str(self.id)
