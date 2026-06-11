"""SQLAlchemy models package.

Empty by design in Sprint 0. Domain tables (tenants, filings, line items,
computed returns, audit log, …) are introduced in later sprints per
DATABASE_DESIGN.md. Import models here so Alembic autogenerate can see them.
"""

from app.models.base import Base

__all__ = ["Base"]
