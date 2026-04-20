"""
models/base.py
--------------
Base declarativa de SQLAlchemy.
Todos los modelos heredan de esta clase.
"""

from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    """Base común para todos los modelos ORM del sistema."""
    pass
