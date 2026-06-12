"""Amazon B2C MTR CSV adapter (ADR-0008).

Parses the Amazon Merchant Tax Report (B2C variant) and emits
CanonicalTransaction objects. Only this file knows Amazon's column names.

Golden master (sample file MTR_B2C-MAY-2026-A2OB0I7RVV7DLG.csv):
  35 rows: 22 Shipment + 12 Cancel + 1 Refund
  success_records = 23 (Shipment + Refund; Cancels are excluded)
  net_or_taxable_sale = ₹6,056.15
"""

import csv
import io
import uuid
from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal, InvalidOperation

from app.domain.canonical import (
    CanonicalTransaction,
    DocumentType,
    Platform,
    SupplyType,
    TransactionType,
)
from app.domain.state_codes import gstin_state_code, state_name_to_code

# Amazon's operator GSTIN (section 14, u/s 52)
AMAZON_OPERATOR_GSTIN = "27AAICA3918J1CT"

# Amazon B2C date format in CSV cells: "2026-05-17 13:13:05"
_DATE_FMT = "%Y-%m-%d %H:%M:%S"


@dataclass
class ParseResult:
    """Output of parse_amazon_b2c_csv."""

    transactions: list[CanonicalTransaction]
    rejected_rows: list[dict[str, str]]   # raw dicts of rows that failed parsing
    rejection_reasons: list[str]          # parallel to rejected_rows


# ---------------------------------------------------------------------------
# Public entry point
# ---------------------------------------------------------------------------


def parse_amazon_b2c_csv(
    raw_bytes: bytes,
    seller_gstin: str,
) -> ParseResult:
    """Parse raw bytes of an Amazon B2C MTR CSV.

    Rows whose Transaction Type is 'Cancel' are included in the output as
    excluded transactions (is_excluded=True). Malformed rows are collected in
    rejected_rows rather than raising.

    Args:
        raw_bytes: The CSV file content.
        seller_gstin: The seller's GSTIN (used to derive supply_type).

    Returns:
        ParseResult with canonical transactions and any rejected row details.
    """
    seller_state = gstin_state_code(seller_gstin)
    text = raw_bytes.decode("utf-8-sig")  # strip BOM if present
    reader = csv.DictReader(io.StringIO(text))

    transactions: list[CanonicalTransaction] = []
    rejected_rows: list[dict[str, str]] = []
    rejection_reasons: list[str] = []

    for row in reader:
        try:
            txn = _parse_row(row, seller_state)
            transactions.append(txn)
        except Exception as exc:  # noqa: BLE001
            rejected_rows.append(dict(row))
            rejection_reasons.append(str(exc))

    return ParseResult(
        transactions=transactions,
        rejected_rows=rejected_rows,
        rejection_reasons=rejection_reasons,
    )


# ---------------------------------------------------------------------------
# Row-level parsing
# ---------------------------------------------------------------------------


def _parse_row(row: dict[str, str], seller_state: str) -> CanonicalTransaction:
    """Convert one CSV row dict into a CanonicalTransaction."""
    txn_type_raw = row.get("Transaction Type", "").strip()
    txn_type = _map_transaction_type(txn_type_raw)

    is_cancel = txn_type == TransactionType.CANCEL
    is_refund = txn_type == TransactionType.REFUND
    is_excluded = is_cancel  # cancels are excluded; refunds are kept (negative)

    # --- Document identifiers ---
    invoice_no = row.get("Invoice Number", "").strip() or None
    invoice_date = _parse_date_optional(row.get("Invoice Date", ""))
    credit_note_no = row.get("Credit Note No", "").strip() or None
    credit_note_date = _parse_date_optional(row.get("Credit Note Date", ""))

    doc_type = DocumentType.CREDIT_NOTE if is_refund else DocumentType.INVOICE
    original_ref = invoice_no if is_refund else None

    # --- Place of supply ---
    ship_to_state_raw = row.get("Ship To State", "").strip()
    pos_code = state_name_to_code(ship_to_state_raw)
    if pos_code is None:
        if is_cancel:
            # Cancelled orders sometimes have empty ship-to state; use seller state
            pos_code = seller_state
        else:
            raise ValueError(f"Unknown ship-to state: {ship_to_state_raw!r}")

    supply_type = SupplyType.INTRA if pos_code == seller_state else SupplyType.INTER

    # --- HSN / goods ---
    hsn_code = row.get("Hsn/sac", "").strip() or None
    quantity = _decimal(row.get("Quantity", "0"))

    # --- Tax rates — normalise to GST percentage (0.05 → 5.00) ---
    igst_rate_raw = _decimal(row.get("Igst Rate", "0"))
    cgst_rate_raw = _decimal(row.get("Cgst Rate", "0"))
    sgst_rate_raw = _decimal(row.get("Sgst Rate", "0"))
    rate = (igst_rate_raw + cgst_rate_raw + sgst_rate_raw) * 100  # e.g. 5.00

    # --- Money amounts — always store as positive magnitudes ---
    taxable_value = _abs_decimal(row.get("Tax Exclusive Gross", "0"))
    igst = _abs_decimal(row.get("Igst Tax", "0"))
    cgst = _abs_decimal(row.get("Cgst Tax", "0"))
    sgst = _abs_decimal(row.get("Sgst Tax", "0"))
    cess = _abs_decimal(row.get("Compensatory Cess Tax", "0"))
    invoice_value = _abs_decimal(row.get("Invoice Amount", "0"))

    # --- TCS (u/s 52) ---
    tcs_igst = _abs_decimal(row.get("Tcs Igst Amount", "0"))
    tcs_cgst = _abs_decimal(row.get("Tcs Cgst Amount", "0"))
    tcs_sgst = _abs_decimal(row.get("Tcs Sgst Amount", "0"))

    # --- Source reference (order id + shipment id for traceability) ---
    order_id = row.get("Order Id", "").strip()
    shipment_id = row.get("Shipment Id", "").strip()
    source_reference = f"order:{order_id}|shipment:{shipment_id}"

    return CanonicalTransaction(
        transaction_id=uuid.uuid4(),
        platform=Platform.AMAZON_B2C,
        document_type=doc_type,
        transaction_type=txn_type,
        invoice_no=invoice_no,
        invoice_date=invoice_date,
        credit_note_no=credit_note_no,
        credit_note_date=credit_note_date,
        original_invoice_ref=original_ref,
        pos_state_code=pos_code,
        customer_state_raw=ship_to_state_raw or None,
        supply_type=supply_type,
        hsn_code=hsn_code,
        uqc="PCS",
        quantity=quantity,
        rate=rate,
        taxable_value=taxable_value,
        igst=igst,
        cgst=cgst,
        sgst=sgst,
        cess=cess,
        invoice_value=invoice_value,
        tcs_igst=tcs_igst,
        tcs_cgst=tcs_cgst,
        tcs_sgst=tcs_sgst,
        ecommerce_operator_gstin=AMAZON_OPERATOR_GSTIN,
        source_reference=source_reference,
        is_excluded=is_excluded,
        buyer_gstin=None,   # B2C — no buyer GSTIN
        buyer_name=None,
    )


def _map_transaction_type(raw: str) -> TransactionType:
    mapping = {
        "shipment": TransactionType.SALE,
        "refund": TransactionType.REFUND,
        "cancel": TransactionType.CANCEL,
        "cancellation": TransactionType.CANCEL,
    }
    key = raw.strip().lower()
    result = mapping.get(key)
    if result is None:
        raise ValueError(f"Unrecognised transaction type: {raw!r}")
    return result


def _parse_date_optional(value: str) -> date | None:
    v = value.strip()
    if not v:
        return None
    try:
        return datetime.strptime(v, _DATE_FMT).date()
    except ValueError:
        # Try date-only format as fallback
        try:
            return datetime.strptime(v[:10], "%Y-%m-%d").date()
        except ValueError:
            return None


def _decimal(value: str) -> Decimal:
    v = value.strip()
    if not v:
        return Decimal("0")
    try:
        return Decimal(v)
    except InvalidOperation:
        return Decimal("0")


def _abs_decimal(value: str) -> Decimal:
    """Parse and return absolute value — magnitudes are always non-negative."""
    return abs(_decimal(value))
