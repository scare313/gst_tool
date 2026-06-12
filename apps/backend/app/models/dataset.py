"""PlatformDataset and LineItem models — the normalised ingestion output."""

import uuid
from datetime import date, datetime
from decimal import Decimal
from typing import TYPE_CHECKING

from sqlalchemy import (
    Boolean,
    Date,
    DateTime,
    Enum,
    ForeignKey,
    Integer,
    Numeric,
    String,
    Text,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base

if TYPE_CHECKING:
    from app.models.filing import Filing
    from app.models.upload import Upload

_MONEY = Numeric(14, 2)
_RATE = Numeric(5, 2)
_QTY = Numeric(12, 3)


class PlatformDataset(Base):
    """Parsed, normalised result of one platform within a filing (RPT-5/6)."""

    __tablename__ = "platform_dataset"

    dataset_id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    tenant_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("tenant.tenant_id"), nullable=False)
    filing_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("filing.filing_id"), nullable=False)
    upload_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("upload.upload_id"), nullable=False
    )
    platform_code: Mapped[str] = mapped_column(String(30), nullable=False)
    success_records: Mapped[int] = mapped_column(Integer, default=0)
    rejected_records: Mapped[int] = mapped_column(Integer, default=0)
    net_or_taxable_sale: Mapped[Decimal] = mapped_column(_MONEY, default=Decimal("0"))
    b2b_sales: Mapped[Decimal] = mapped_column(_MONEY, default=Decimal("0"))
    b2c_sales: Mapped[Decimal] = mapped_column(_MONEY, default=Decimal("0"))
    cdnr: Mapped[Decimal] = mapped_column(_MONEY, default=Decimal("0"))
    nil_rated: Mapped[Decimal] = mapped_column(_MONEY, default=Decimal("0"))
    hsn_total: Mapped[Decimal] = mapped_column(_MONEY, default=Decimal("0"))
    is_current: Mapped[bool] = mapped_column(Boolean, default=True)
    parsed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    filing: Mapped["Filing"] = relationship(back_populates="datasets")
    upload: Mapped["Upload"] = relationship(back_populates="dataset")
    line_items: Mapped[list["LineItem"]] = relationship(back_populates="dataset")


class LineItem(Base):
    """One canonical normalised transaction line — editable source of truth."""

    __tablename__ = "line_item"

    line_item_id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    tenant_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("tenant.tenant_id"), nullable=False)
    filing_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("filing.filing_id"), nullable=False)
    dataset_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("platform_dataset.dataset_id"), nullable=False
    )
    platform_code: Mapped[str] = mapped_column(String(30), nullable=False)

    # Document classification
    doc_type: Mapped[str] = mapped_column(
        Enum("invoice", "credit_note", name="doc_type_enum"), nullable=False
    )
    transaction_type: Mapped[str] = mapped_column(
        Enum("sale", "return", "refund", "cancel", name="transaction_type_enum"), nullable=False
    )

    # Document identifiers
    invoice_no: Mapped[str | None] = mapped_column(String(50))
    invoice_date: Mapped[date | None] = mapped_column(Date)
    credit_note_no: Mapped[str | None] = mapped_column(String(50))
    credit_note_date: Mapped[date | None] = mapped_column(Date)
    original_invoice_ref: Mapped[str | None] = mapped_column(String(50))

    # Buyer (presence → B2B)
    buyer_gstin: Mapped[str | None] = mapped_column(String(15))
    buyer_name: Mapped[str | None] = mapped_column(String(255))

    # Place of supply
    pos_state_code: Mapped[str] = mapped_column(String(2), nullable=False)
    customer_state_raw: Mapped[str | None] = mapped_column(String(60))
    supply_type: Mapped[str] = mapped_column(
        Enum("intra", "inter", name="supply_type_enum"), nullable=False
    )

    # Goods classification
    hsn_code: Mapped[str | None] = mapped_column(String(8))
    uqc: Mapped[str | None] = mapped_column(String(10))
    quantity: Mapped[Decimal | None] = mapped_column(_QTY)
    rate: Mapped[Decimal | None] = mapped_column(_RATE)

    # Money (always stored as positive magnitude; transaction_type carries sign)
    taxable_value: Mapped[Decimal] = mapped_column(_MONEY, nullable=False, default=Decimal("0"))
    igst: Mapped[Decimal] = mapped_column(_MONEY, nullable=False, default=Decimal("0"))
    cgst: Mapped[Decimal] = mapped_column(_MONEY, nullable=False, default=Decimal("0"))
    sgst: Mapped[Decimal] = mapped_column(_MONEY, nullable=False, default=Decimal("0"))
    cess: Mapped[Decimal] = mapped_column(_MONEY, nullable=False, default=Decimal("0"))
    invoice_value: Mapped[Decimal] = mapped_column(_MONEY, nullable=False, default=Decimal("0"))

    # TCS collected by operator (u/s 52)
    tcs_igst: Mapped[Decimal] = mapped_column(_MONEY, nullable=False, default=Decimal("0"))
    tcs_cgst: Mapped[Decimal] = mapped_column(_MONEY, nullable=False, default=Decimal("0"))
    tcs_sgst: Mapped[Decimal] = mapped_column(_MONEY, nullable=False, default=Decimal("0"))

    # Operator
    ecommerce_operator_gstin: Mapped[str | None] = mapped_column(String(15))

    # Traceability back to the raw row
    source_reference: Mapped[str | None] = mapped_column(Text)

    # Flags
    is_excluded: Mapped[bool] = mapped_column(Boolean, default=False)
    is_manually_edited: Mapped[bool] = mapped_column(Boolean, default=False)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    dataset: Mapped["PlatformDataset"] = relationship(back_populates="line_items")
