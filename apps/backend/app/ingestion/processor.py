"""Ingestion job processor.

Runs inside the background worker. For a given IngestionJob:
  1. Loads the raw file from object storage.
  2. Dispatches to the correct platform adapter.
  3. Persists the PlatformDataset and LineItems.
  4. Updates the IngestionJob and Upload status.

No GST computation happens here (Sprint 2).
"""

import uuid
from datetime import UTC, datetime
from decimal import Decimal

from sqlalchemy import update
from sqlalchemy.ext.asyncio import AsyncSession

from app.adapters.amazon_b2c import ParseResult, parse_amazon_b2c_csv
from app.domain.canonical import CanonicalTransaction, TransactionType
from app.models.dataset import LineItem, PlatformDataset
from app.models.filing import Filing, GstinRegistration
from app.models.upload import IngestionJob, Upload
from app.storage import StorageBackend


async def process_job(
    job_id: uuid.UUID,
    session: AsyncSession,
    storage: StorageBackend,
) -> None:
    """Process one ingestion job end-to-end.

    Called by the background worker. Handles its own error recording so the
    worker loop can continue after a failure.
    """
    job = await session.get(IngestionJob, job_id)
    if job is None or job.status != "queued":
        return

    # Mark running
    job.status = "running"
    job.started_at = datetime.now(UTC)
    await session.commit()

    try:
        await _run(job, session, storage)
    except Exception as exc:  # noqa: BLE001
        await session.rollback()
        job = await session.get(IngestionJob, job_id)
        if job:
            job.status = "failed"
            job.finished_at = datetime.now(UTC)
            job.error_summary = {"error": str(exc)}
            await session.execute(
                update(Upload)
                .where(Upload.upload_id == job.upload_id)
                .values(status="failed")
            )
            await session.commit()
        raise


async def _run(
    job: IngestionJob,
    session: AsyncSession,
    storage: StorageBackend,
) -> None:
    upload = await session.get(Upload, job.upload_id)
    if upload is None:
        raise RuntimeError(f"Upload {job.upload_id} not found for job {job.job_id}")

    # Load raw file
    raw_bytes = await storage.get(upload.object_storage_key)

    # Resolve seller GSTIN from the filing
    filing = await session.get(Filing, upload.filing_id)
    if filing is None:
        raise RuntimeError(f"Filing {upload.filing_id} not found")
    reg = await session.get(GstinRegistration, filing.gstin_registration_id)
    if reg is None:
        raise RuntimeError(f"GstinRegistration not found for filing {filing.filing_id}")

    # Dispatch to adapter
    platform = upload.platform_code
    if platform == "amazon_b2c":
        result = parse_amazon_b2c_csv(raw_bytes, reg.gstin)
    else:
        raise ValueError(f"No adapter for platform: {platform}")

    # Supersede any existing current dataset for this (filing, platform)
    await session.execute(
        update(PlatformDataset)
        .where(
            PlatformDataset.filing_id == filing.filing_id,
            PlatformDataset.platform_code == platform,
            PlatformDataset.is_current.is_(True),
        )
        .values(is_current=False)
    )

    # Persist dataset + line items
    dataset = await _persist_dataset(
        result=result,
        job=job,
        upload=upload,
        filing=filing,
        session=session,
    )

    # Update job
    non_excluded = [t for t in result.transactions if not t.is_excluded]
    job.status = "succeeded"
    job.finished_at = datetime.now(UTC)
    job.records_total = len(result.transactions)
    job.records_succeeded = len(non_excluded)
    job.records_rejected = len(result.rejected_rows)
    if result.rejected_rows:
        job.error_summary = {
            str(i): r for i, r in enumerate(result.rejection_reasons)
        }

    upload.status = "processed"
    await session.commit()
    _ = dataset  # referenced above


async def _persist_dataset(
    result: ParseResult,
    job: IngestionJob,
    upload: Upload,
    filing: Filing,
    session: AsyncSession,
) -> PlatformDataset:
    non_excluded = [t for t in result.transactions if not t.is_excluded]

    net_taxable = _net_taxable(non_excluded)
    b2c_net = _net_taxable([t for t in non_excluded if t.buyer_gstin is None])
    b2b_net = _net_taxable([t for t in non_excluded if t.buyer_gstin is not None])

    dataset = PlatformDataset(
        dataset_id=uuid.uuid4(),
        tenant_id=job.tenant_id,
        filing_id=filing.filing_id,
        upload_id=upload.upload_id,
        platform_code=upload.platform_code,
        success_records=len(non_excluded),
        rejected_records=len(result.rejected_rows),
        net_or_taxable_sale=net_taxable,
        b2b_sales=b2b_net,
        b2c_sales=b2c_net,
        cdnr=Decimal("0"),
        nil_rated=Decimal("0"),
        hsn_total=net_taxable,
        is_current=True,
    )
    session.add(dataset)
    await session.flush()  # get dataset_id

    line_items = [
        _transaction_to_line_item(txn, dataset, job.tenant_id, filing.filing_id)
        for txn in result.transactions
    ]
    session.add_all(line_items)

    return dataset


def _net_taxable(transactions: list[CanonicalTransaction]) -> Decimal:
    """Sum taxable values, subtracting RETURN/REFUND rows."""
    total = Decimal("0")
    for t in transactions:
        if t.transaction_type in (TransactionType.RETURN, TransactionType.REFUND):
            total -= t.taxable_value
        else:
            total += t.taxable_value
    return total


def _transaction_to_line_item(
    txn: CanonicalTransaction,
    dataset: PlatformDataset,
    tenant_id: uuid.UUID,
    filing_id: uuid.UUID,
) -> LineItem:
    return LineItem(
        line_item_id=txn.transaction_id,
        tenant_id=tenant_id,
        filing_id=filing_id,
        dataset_id=dataset.dataset_id,
        platform_code=txn.platform.value,
        doc_type=txn.document_type.value,
        transaction_type=txn.transaction_type.value,
        invoice_no=txn.invoice_no,
        invoice_date=txn.invoice_date,
        credit_note_no=txn.credit_note_no,
        credit_note_date=txn.credit_note_date,
        original_invoice_ref=txn.original_invoice_ref,
        buyer_gstin=txn.buyer_gstin,
        buyer_name=txn.buyer_name,
        pos_state_code=txn.pos_state_code,
        customer_state_raw=txn.customer_state_raw,
        supply_type=txn.supply_type.value,
        hsn_code=txn.hsn_code,
        uqc=txn.uqc,
        quantity=txn.quantity,
        rate=txn.rate,
        taxable_value=txn.taxable_value,
        igst=txn.igst,
        cgst=txn.cgst,
        sgst=txn.sgst,
        cess=txn.cess,
        invoice_value=txn.invoice_value,
        tcs_igst=txn.tcs_igst,
        tcs_cgst=txn.tcs_cgst,
        tcs_sgst=txn.tcs_sgst,
        ecommerce_operator_gstin=txn.ecommerce_operator_gstin,
        source_reference=txn.source_reference,
        is_excluded=txn.is_excluded,
        is_manually_edited=txn.is_manually_edited,
    )
