"""Parser tests for the Amazon B2C adapter.

Uses the real sample file input_data/Amazon/MTR_B2C-MAY-2026-A2OB0I7RVV7DLG.csv.

Golden master (CANONICAL_DATA_MODEL.md acceptance criteria):
  - 35 rows total: 22 Shipment + 12 Cancel + 1 Refund
  - success_records = 23  (non-cancelled)
  - net_or_taxable_sale = ₹6,056.15
"""

from decimal import Decimal
from pathlib import Path

import pytest

from app.adapters.amazon_b2c import AMAZON_OPERATOR_GSTIN, parse_amazon_b2c_csv
from app.domain.canonical import DocumentType, SupplyType, TransactionType

SAMPLE_CSV = (
    Path(__file__).parents[4] / "input_data" / "Amazon" / "MTR_B2C-MAY-2026-A2OB0I7RVV7DLG.csv"
)
SELLER_GSTIN = "27ABGFB5693P1ZN"


@pytest.fixture
def sample_bytes() -> bytes:
    return SAMPLE_CSV.read_bytes()


@pytest.fixture
def parse_result(sample_bytes: bytes):  # type: ignore[no-untyped-def]
    return parse_amazon_b2c_csv(sample_bytes, SELLER_GSTIN)


class TestRowCounts:
    def test_no_rejected_rows(self, parse_result) -> None:  # type: ignore[no-untyped-def]
        assert parse_result.rejected_rows == []

    def test_total_transaction_count(self, parse_result) -> None:  # type: ignore[no-untyped-def]
        assert len(parse_result.transactions) == 35

    def test_cancel_rows_are_excluded(self, parse_result) -> None:  # type: ignore[no-untyped-def]
        excluded = [t for t in parse_result.transactions if t.is_excluded]
        assert len(excluded) == 12

    def test_success_records(self, parse_result) -> None:  # type: ignore[no-untyped-def]
        """Non-excluded count matches golden master: 23."""
        non_excluded = [t for t in parse_result.transactions if not t.is_excluded]
        assert len(non_excluded) == 23

    def test_shipment_count(self, parse_result) -> None:  # type: ignore[no-untyped-def]
        sales = [t for t in parse_result.transactions if t.transaction_type == TransactionType.SALE]
        assert len(sales) == 22

    def test_refund_count(self, parse_result) -> None:  # type: ignore[no-untyped-def]
        refunds = [
            t for t in parse_result.transactions
            if t.transaction_type == TransactionType.REFUND
        ]
        assert len(refunds) == 1


class TestGoldenMasterTotals:
    def test_net_taxable_sale(self, parse_result) -> None:  # type: ignore[no-untyped-def]
        """Net taxable value across non-excluded rows = ₹6,056.15."""
        non_excluded = [t for t in parse_result.transactions if not t.is_excluded]
        net = sum(
            (-t.taxable_value if t.transaction_type == TransactionType.REFUND else t.taxable_value)
            for t in non_excluded
        )
        assert net == Decimal("6056.15")

    def test_taxable_values_are_non_negative(self, parse_result) -> None:  # type: ignore[no-untyped-def]
        """Magnitudes always stored positive (CANONICAL_DATA_MODEL.md §2)."""
        for t in parse_result.transactions:
            assert t.taxable_value >= Decimal("0"), f"Negative taxable for {t.source_reference}"


class TestShipmentRow:
    def test_first_shipment_fields(self, parse_result) -> None:  # type: ignore[no-untyped-def]
        """IN-1 — inter-state shipment to Andhra Pradesh (37 ≠ 27)."""
        txn = next(t for t in parse_result.transactions if t.invoice_no == "IN-1")

        assert txn.transaction_type == TransactionType.SALE
        assert txn.document_type == DocumentType.INVOICE
        assert txn.pos_state_code == "37"          # ANDHRA PRADESH
        assert txn.supply_type == SupplyType.INTER
        assert txn.taxable_value == Decimal("284.76")
        assert txn.igst == Decimal("14.24")
        assert txn.cgst == Decimal("0")
        assert txn.sgst == Decimal("0")
        assert txn.tcs_igst == Decimal("1.42")
        assert txn.hsn_code == "6505"
        assert txn.uqc == "PCS"
        assert txn.rate == Decimal("5.00")
        assert txn.ecommerce_operator_gstin == AMAZON_OPERATOR_GSTIN
        assert txn.buyer_gstin is None  # B2C


class TestRefundRow:
    def test_refund_fields(self, parse_result) -> None:  # type: ignore[no-untyped-def]
        """IN-8 refund — intra-state (Maharashtra 27 == 27)."""
        txn = next(
            t for t in parse_result.transactions
            if t.transaction_type == TransactionType.REFUND
        )

        assert txn.document_type == DocumentType.CREDIT_NOTE
        assert txn.credit_note_no == "CN-1"
        assert txn.original_invoice_ref == "IN-8"
        assert txn.pos_state_code == "27"          # MAHARASHTRA
        assert txn.supply_type == SupplyType.INTRA
        assert txn.taxable_value == Decimal("284.76")   # magnitude, not negative
        assert txn.cgst == Decimal("7.12")
        assert txn.sgst == Decimal("7.12")
        assert txn.igst == Decimal("0")
        assert not txn.is_excluded


class TestCancelRow:
    def test_cancel_is_excluded(self, parse_result) -> None:  # type: ignore[no-untyped-def]
        cancels = [
            t for t in parse_result.transactions
            if t.transaction_type == TransactionType.CANCEL
        ]
        assert all(t.is_excluded for t in cancels)

    def test_cancel_has_zero_taxable(self, parse_result) -> None:  # type: ignore[no-untyped-def]
        cancels = [
            t for t in parse_result.transactions
            if t.transaction_type == TransactionType.CANCEL
        ]
        for t in cancels:
            assert t.taxable_value == Decimal("0")


class TestSupplyTypeDerivation:
    def test_intra_state_gets_intra(self, parse_result) -> None:  # type: ignore[no-untyped-def]
        """Rows shipping to Maharashtra (27) must be INTRA."""
        intra = [
            t for t in parse_result.transactions
            if t.pos_state_code == "27" and not t.is_excluded
        ]
        assert all(t.supply_type == SupplyType.INTRA for t in intra)

    def test_inter_state_gets_inter(self, parse_result) -> None:  # type: ignore[no-untyped-def]
        """Rows shipping to any other state must be INTER."""
        inter = [
            t for t in parse_result.transactions
            if t.pos_state_code != "27" and not t.is_excluded
        ]
        assert all(t.supply_type == SupplyType.INTER for t in inter)


class TestSourceReference:
    def test_source_reference_contains_order_id(self, parse_result) -> None:  # type: ignore[no-untyped-def]
        for t in parse_result.transactions:
            assert "order:" in t.source_reference

    def test_source_reference_contains_shipment_id(self, parse_result) -> None:  # type: ignore[no-untyped-def]
        for t in parse_result.transactions:
            assert "shipment:" in t.source_reference


class TestMalformedInput:
    def test_unknown_transaction_type_is_rejected(self) -> None:
        csv_content = (
            b"Seller Gstin,Invoice Number,Invoice Date,Transaction Type,Order Id,"
            b"Shipment Id,Shipment Date,Order Date,Shipment Item Id,Quantity,"
            b"Item Description,Asin,Hsn/sac,Sku,Product Tax Code,"
            b"Bill From City,Bill From State,Bill From Country,Bill From Postal Code,"
            b"Ship From City,Ship From State,Ship From Country,Ship From Postal Code,"
            b"Ship To City,Ship To State,Ship To Country,Ship To Postal Code,"
            b"Invoice Amount,Tax Exclusive Gross,Total Tax Amount,"
            b"Cgst Rate,Sgst Rate,Utgst Rate,Igst Rate,Compensatory Cess Rate,"
            b"Principal Amount,Principal Amount Basis,"
            b"Cgst Tax,Sgst Tax,Igst Tax,Utgst Tax,Compensatory Cess Tax,"
            b"Shipping Amount,Shipping Amount Basis,"
            b"Shipping Cgst Tax,Shipping Sgst Tax,Shipping Utgst Tax,Shipping Igst Tax,"
            b"Shipping Cess Tax Amount,Gift Wrap Amount,Gift Wrap Amount Basis,"
            b"Gift Wrap Cgst Tax,Gift Wrap Sgst Tax,Gift Wrap Utgst Tax,"
            b"Gift Wrap Igst Tax,Gift Wrap Compensatory Cess Tax,"
            b"Item Promo Discount,Item Promo Discount Basis,Item Promo Tax,"
            b"Shipping Promo Discount,Shipping Promo Discount Basis,Shipping Promo Tax,"
            b"Gift Wrap Promo Discount,Gift Wrap Promo Discount Basis,Gift Wrap Promo Tax,"
            b"Tcs Cgst Rate,Tcs Cgst Amount,Tcs Sgst Rate,Tcs Sgst Amount,"
            b"Tcs Utgst Rate,Tcs Utgst Amount,Tcs Igst Rate,Tcs Igst Amount,"
            b"Warehouse Id,Fulfillment Channel,Payment Method Code,"
            b"Credit Note No,Credit Note Date\n"
            b"27ABGFB5693P1ZN,IN-99,2026-05-01 10:00:00,UNKNOWN_TYPE,ORD-1,"
            b"SHP-1,,,,1,,B0TEST,6505,SKU1,A_GEN_SUPERREDUCED,"
            b"Pune,MAHARASHTRA,IN,411042,Pune,MAHARASHTRA,IN,411042,"
            b"Mumbai,MAHARASHTRA,IN,400001,"
            b"299,284.76,14.24,0,0,0,0.05,0,299,284.76,"
            b"0,0,14.24,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,"
            b"0,0,0,0,0,0,0,0,0.005,1.42,,,\n"
        )
        result = parse_amazon_b2c_csv(csv_content, "27ABGFB5693P1ZN")
        assert len(result.rejected_rows) == 1
        assert "UNKNOWN_TYPE" in result.rejection_reasons[0]

    def test_empty_csv_returns_empty_result(self) -> None:
        csv_content = b"Seller Gstin,Invoice Number,Transaction Type\n"
        result = parse_amazon_b2c_csv(csv_content, "27ABGFB5693P1ZN")
        assert result.transactions == []
        assert result.rejected_rows == []
