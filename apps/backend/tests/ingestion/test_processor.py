"""Canonical mapping tests — adapter output → LineItem persistence logic.

These tests do not require a database; they test the pure mapping functions.
"""

import uuid
from decimal import Decimal
from pathlib import Path
from unittest.mock import MagicMock

import pytest

from app.adapters.amazon_b2c import parse_amazon_b2c_csv
from app.domain.canonical import TransactionType
from app.ingestion.processor import _net_taxable, _transaction_to_line_item

SAMPLE_CSV = (
    Path(__file__).parents[4] / "input_data" / "Amazon" / "MTR_B2C-MAY-2026-A2OB0I7RVV7DLG.csv"
)
SELLER_GSTIN = "27ABGFB5693P1ZN"


@pytest.fixture
def transactions():  # type: ignore[no-untyped-def]
    raw = SAMPLE_CSV.read_bytes()
    result = parse_amazon_b2c_csv(raw, SELLER_GSTIN)
    return result.transactions


@pytest.fixture
def non_excluded(transactions):  # type: ignore[no-untyped-def]
    return [t for t in transactions if not t.is_excluded]


class TestNetTaxable:
    def test_golden_master_net(self, non_excluded) -> None:
        """Net taxable of the full sample = ₹6,056.15 (golden master)."""
        assert _net_taxable(non_excluded) == Decimal("6056.15")

    def test_shipments_only(self, transactions) -> None:
        sales = [t for t in transactions if t.transaction_type == TransactionType.SALE]
        assert _net_taxable(sales) == Decimal("6340.91")

    def test_refund_subtracts(self, transactions) -> None:
        refund = [t for t in transactions if t.transaction_type == TransactionType.REFUND]
        assert _net_taxable(refund) == Decimal("-284.76")

    def test_empty_list(self) -> None:
        assert _net_taxable([]) == Decimal("0")


class TestTransactionToLineItem:
    def test_sale_maps_correctly(self, non_excluded) -> None:
        sale = next(t for t in non_excluded if t.transaction_type == TransactionType.SALE)
        dataset = MagicMock()
        dataset.dataset_id = uuid.uuid4()

        item = _transaction_to_line_item(sale, dataset, uuid.uuid4(), uuid.uuid4())

        assert item.line_item_id == sale.transaction_id
        assert item.doc_type == "invoice"
        assert item.transaction_type == "sale"
        assert item.taxable_value == sale.taxable_value
        assert item.is_excluded is False
        assert item.ecommerce_operator_gstin == "27AAICA3918J1CT"

    def test_refund_maps_correctly(self, non_excluded) -> None:
        refund = next(t for t in non_excluded if t.transaction_type == TransactionType.REFUND)
        dataset = MagicMock()
        dataset.dataset_id = uuid.uuid4()

        item = _transaction_to_line_item(refund, dataset, uuid.uuid4(), uuid.uuid4())

        assert item.doc_type == "credit_note"
        assert item.transaction_type == "refund"
        assert item.credit_note_no == "CN-1"
        assert item.taxable_value == Decimal("284.76")   # positive magnitude
        assert item.is_excluded is False

    def test_cancel_maps_as_excluded(self, transactions) -> None:
        cancel = next(t for t in transactions if t.transaction_type == TransactionType.CANCEL)
        dataset = MagicMock()
        dataset.dataset_id = uuid.uuid4()

        item = _transaction_to_line_item(cancel, dataset, uuid.uuid4(), uuid.uuid4())

        assert item.transaction_type == "cancel"
        assert item.is_excluded is True

    def test_supply_type_preserved(self, non_excluded) -> None:
        for t in non_excluded:
            dataset = MagicMock()
            dataset.dataset_id = uuid.uuid4()
            item = _transaction_to_line_item(t, dataset, uuid.uuid4(), uuid.uuid4())
            assert item.supply_type == t.supply_type.value

    def test_tenant_id_injected(self, non_excluded) -> None:
        txn = non_excluded[0]
        tenant_id = uuid.uuid4()
        filing_id = uuid.uuid4()
        dataset = MagicMock()
        dataset.dataset_id = uuid.uuid4()

        item = _transaction_to_line_item(txn, dataset, tenant_id, filing_id)

        assert item.tenant_id == tenant_id
        assert item.filing_id == filing_id


class TestAllRowsMapCleanly:
    def test_all_transactions_map_without_error(self, transactions) -> None:
        """Every row from the sample file must map to a LineItem without raising."""
        tenant_id = uuid.uuid4()
        filing_id = uuid.uuid4()
        dataset = MagicMock()
        dataset.dataset_id = uuid.uuid4()

        items = [
            _transaction_to_line_item(t, dataset, tenant_id, filing_id)
            for t in transactions
        ]
        assert len(items) == 35
