"""Declarative base for ORM models.

Only the metadata/base is defined in Sprint 0. No concrete tables yet.
"""

from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    """Shared declarative base. All future ORM models inherit from this."""
