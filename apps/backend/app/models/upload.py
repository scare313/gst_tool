"""Upload and ingestion-job models (ADR-0003, ADR-0007)."""

import uuid
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, Enum, ForeignKey, Integer, String, Text, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base

if TYPE_CHECKING:
    from app.models.dataset import PlatformDataset
    from app.models.filing import Filing


class Upload(Base):
    """A raw file the user submitted; the file itself lives in object storage."""

    __tablename__ = "upload"

    upload_id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    tenant_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("tenant.tenant_id"), nullable=False)
    filing_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("filing.filing_id"), nullable=False)
    platform_code: Mapped[str] = mapped_column(String(30), nullable=False)
    original_filename: Mapped[str] = mapped_column(String(500), nullable=False)
    object_storage_key: Mapped[str] = mapped_column(Text, nullable=False)
    content_hash: Mapped[str | None] = mapped_column(String(64))
    byte_size: Mapped[int] = mapped_column(Integer, nullable=False)
    status: Mapped[str] = mapped_column(
        Enum("stored", "queued", "processed", "failed", "superseded", name="upload_status_enum"),
        default="stored",
    )
    uploaded_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    filing: Mapped["Filing"] = relationship(back_populates="uploads")
    ingestion_job: Mapped["IngestionJob | None"] = relationship(back_populates="upload")
    dataset: Mapped["PlatformDataset | None"] = relationship(back_populates="upload")


class IngestionJob(Base):
    """Async worker job that parses one upload (ADR-0003)."""

    __tablename__ = "ingestion_job"

    job_id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    tenant_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("tenant.tenant_id"), nullable=False)
    upload_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("upload.upload_id"), nullable=False, unique=True
    )
    status: Mapped[str] = mapped_column(
        Enum("queued", "running", "succeeded", "failed", name="job_status_enum"),
        default="queued",
    )
    records_total: Mapped[int | None] = mapped_column(Integer)
    records_succeeded: Mapped[int | None] = mapped_column(Integer)
    records_rejected: Mapped[int | None] = mapped_column(Integer)
    error_summary: Mapped[dict[str, str] | None] = mapped_column(JSONB)
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    upload: Mapped["Upload"] = relationship(back_populates="ingestion_job")
