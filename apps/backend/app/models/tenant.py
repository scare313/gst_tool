"""Tenant and user models (ADR-0005 — logical multi-tenancy)."""

import uuid
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, Enum, ForeignKey, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base

if TYPE_CHECKING:
    from app.models.filing import GstinRegistration


class Tenant(Base):
    __tablename__ = "tenant"

    tenant_id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    name: Mapped[str] = mapped_column(String(255))
    type: Mapped[str] = mapped_column(
        Enum("seller", "accountant_firm", name="tenant_type_enum"), default="seller"
    )
    status: Mapped[str] = mapped_column(
        Enum("active", "suspended", "closed", name="tenant_status_enum"), default="active"
    )
    data_region: Mapped[str] = mapped_column(String(20), default="ap-south-1")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    gstin_registrations: Mapped[list["GstinRegistration"]] = relationship(
        back_populates="tenant"
    )


class AppUser(Base):
    __tablename__ = "app_user"

    user_id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    tenant_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("tenant.tenant_id"), nullable=False)
    email: Mapped[str] = mapped_column(String(255))
    display_name: Mapped[str] = mapped_column(String(255))
    role: Mapped[str] = mapped_column(
        Enum("owner", "preparer", "viewer", name="user_role_enum"), default="owner"
    )
    status: Mapped[str] = mapped_column(
        Enum("invited", "active", "disabled", name="user_status_enum"), default="active"
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )
