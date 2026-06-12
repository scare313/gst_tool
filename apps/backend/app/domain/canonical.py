"""Canonical transaction types (CANONICAL_DATA_MODEL.md §2).

These are the in-memory representations emitted by adapters and consumed
by the persistence layer. They are NOT ORM models.
"""

import uuid
from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal
from enum import StrEnum


class Platform(StrEnum):
    AMAZON_B2C = "amazon_b2c"
    AMAZON_B2B = "amazon_b2b"
    MEESHO = "meesho"
    FLIPKART = "flipkart"
    GST_PORTAL_TCS = "gst_portal_tcs"


class DocumentType(StrEnum):
    INVOICE = "invoice"
    CREDIT_NOTE = "credit_note"


class TransactionType(StrEnum):
    SALE = "sale"
    RETURN = "return"
    REFUND = "refund"
    CANCEL = "cancel"


class SupplyType(StrEnum):
    INTRA = "intra"
    INTER = "inter"


@dataclass
class CanonicalTransaction:
    """One normalised line event emitted by a platform adapter."""

    transaction_id: uuid.UUID
    platform: Platform
    document_type: DocumentType
    transaction_type: TransactionType

    # Document identifiers
    invoice_no: str | None
    invoice_date: date | None
    credit_note_no: str | None
    credit_note_date: date | None
    original_invoice_ref: str | None

    # Place of supply
    pos_state_code: str          # VP-2: 2-digit code
    customer_state_raw: str | None  # original text from source
    supply_type: SupplyType

    # Goods
    hsn_code: str | None
    uqc: str | None
    quantity: Decimal
    rate: Decimal                # GST rate as %; e.g. Decimal("5.00")

    # Money — always stored as positive magnitude (CANONICAL_DATA_MODEL.md §2)
    taxable_value: Decimal
    igst: Decimal
    cgst: Decimal
    sgst: Decimal
    cess: Decimal
    invoice_value: Decimal

    # TCS collected by operator (u/s 52) — positive magnitudes
    tcs_igst: Decimal
    tcs_cgst: Decimal
    tcs_sgst: Decimal

    # Operator
    ecommerce_operator_gstin: str | None

    # Traceability
    source_reference: str        # order+shipment id back to raw row

    # Flags
    is_excluded: bool            # True for CANCEL and zero-valued rows
    is_manually_edited: bool = field(default=False)

    # Buyer (absence → B2C, presence → B2B)
    buyer_gstin: str | None = field(default=None)
    buyer_name: str | None = field(default=None)
