"""SQLAlchemy models package.

Import all models here so Alembic autogenerate picks up every table.
"""

from app.models.audit import AuditLog
from app.models.base import Base
from app.models.dataset import LineItem, PlatformDataset
from app.models.filing import Filing, GstinRegistration
from app.models.reference import EcommerceOperator, StateCode
from app.models.tenant import AppUser, Tenant
from app.models.upload import IngestionJob, Upload

__all__ = [
    "AuditLog",
    "AppUser",
    "Base",
    "EcommerceOperator",
    "Filing",
    "GstinRegistration",
    "IngestionJob",
    "LineItem",
    "PlatformDataset",
    "StateCode",
    "Tenant",
    "Upload",
]
