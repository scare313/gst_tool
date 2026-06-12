"""GSTIN registration and GSTR-1 filing models."""

import uuid
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, Enum, ForeignKey, String, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base

if TYPE_CHECKING:
    from app.models.dataset import PlatformDataset
    from app.models.tenant import Tenant
    from app.models.upload import Upload


class GstinRegistration(Base):
    """A GSTIN the tenant prepares returns for."""

    __tablename__ = "gstin_registration"

    gstin_registration_id: Mapped[uuid.UUID] = mapped_column(
        primary_key=True, default=uuid.uuid4
    )
    tenant_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("tenant.tenant_id"), nullable=False)
    gstin: Mapped[str] = mapped_column(String(15), nullable=False)
    state_code: Mapped[str] = mapped_column(String(2), nullable=False)
    legal_name: Mapped[str | None] = mapped_column(String(255))
    trade_name: Mapped[str | None] = mapped_column(String(255))
    default_filing_type: Mapped[str] = mapped_column(
        Enum("monthly", "quarterly", name="filing_type_enum"), default="monthly"
    )
    status: Mapped[str] = mapped_column(
        Enum("active", "cancelled", name="gstin_status_enum"), default="active"
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    tenant: Mapped["Tenant"] = relationship(back_populates="gstin_registrations")
    filings: Mapped[list["Filing"]] = relationship(back_populates="gstin_registration")

    __table_args__ = (UniqueConstraint("tenant_id", "gstin", name="uq_gstin_per_tenant"),)


class Filing(Base):
    """One GSTR-1 preparation for a GSTIN + period — the central aggregate."""

    __tablename__ = "filing"

    filing_id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    tenant_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("tenant.tenant_id"), nullable=False)
    gstin_registration_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("gstin_registration.gstin_registration_id"), nullable=False
    )
    period_code: Mapped[str] = mapped_column(String(6), nullable=False)
    financial_year: Mapped[str] = mapped_column(String(7), nullable=False)
    filing_type: Mapped[str] = mapped_column(
        Enum("monthly", "quarterly", name="filing_frequency_enum"), default="monthly"
    )
    status: Mapped[str] = mapped_column(
        Enum(
            "draft", "importing", "generated", "exported", "filed", "locked",
            name="filing_status_enum",
        ),
        default="draft",
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    gstin_registration: Mapped["GstinRegistration"] = relationship(back_populates="filings")
    uploads: Mapped[list["Upload"]] = relationship(back_populates="filing")
    datasets: Mapped[list["PlatformDataset"]] = relationship(back_populates="filing")

    __table_args__ = (
        UniqueConstraint(
            "gstin_registration_id", "period_code", "filing_type",
            name="uq_filing_per_period",
        ),
    )
