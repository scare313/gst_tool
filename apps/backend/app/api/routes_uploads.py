"""POST /uploads/amazon-b2c — file upload endpoint."""

import uuid
from datetime import UTC, datetime
from typing import Annotated

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.db import get_session
from app.dependencies import get_tenant_id
from app.models.filing import Filing, GstinRegistration
from app.models.upload import IngestionJob, Upload
from app.schemas.upload import UploadResponse
from app.storage import LocalStorageBackend, StorageBackend, make_storage_key, sha256_hex

router = APIRouter(prefix="/uploads", tags=["uploads"])

# Allowed content types for CSV uploads
_ALLOWED_CONTENT_TYPES = {
    "text/csv",
    "application/csv",
    "application/vnd.ms-excel",
    "application/octet-stream",  # some browsers send this for CSV
}

_PLATFORM_CODE = "amazon_b2c"


def get_storage() -> StorageBackend:
    settings = get_settings()
    return LocalStorageBackend(settings.storage_local_root)


@router.post(
    "/amazon-b2c",
    response_model=UploadResponse,
    status_code=status.HTTP_202_ACCEPTED,
    summary="Upload an Amazon B2C MTR CSV and queue ingestion",
)
async def upload_amazon_b2c(
    tenant_id: Annotated[uuid.UUID, Depends(get_tenant_id)],
    session: Annotated[AsyncSession, Depends(get_session)],
    file: Annotated[UploadFile, File(description="Amazon B2C MTR CSV export")],
    gstin: Annotated[
        str, Form(description="Seller GSTIN (15 chars)", min_length=15, max_length=15)
    ],
    period_code: Annotated[
        str, Form(description="Return period MMYYYY", min_length=6, max_length=6)
    ],
    filing_type: Annotated[str, Form(description="monthly or quarterly")] = "monthly",
) -> UploadResponse:
    """Accept an Amazon B2C MTR CSV upload.

    Validates the file, stores it in object storage, creates an Upload record
    and an IngestionJob (status=queued), then returns immediately. The caller
    polls GET /jobs/{job_id} for completion.
    """
    settings = get_settings()
    storage = get_storage()

    # --- File validation ---
    if file.filename and not file.filename.lower().endswith(".csv"):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Only CSV files are accepted for Amazon B2C uploads.",
        )

    raw = await file.read()
    byte_size = len(raw)

    if byte_size == 0:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Uploaded file is empty.",
        )
    if byte_size > settings.max_upload_bytes:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"File exceeds the {settings.max_upload_bytes // 1_048_576} MB limit.",
        )

    content_hash = sha256_hex(raw)
    original_filename = file.filename or "upload.csv"
    storage_key = make_storage_key(tenant_id, _PLATFORM_CODE, original_filename)

    # --- Persist raw file (ADR-0007) ---
    await storage.put(storage_key, raw)

    # --- Resolve / create filing context ---
    reg = await _get_or_create_gstin_registration(session, tenant_id, gstin)
    filing = await _get_or_create_filing(session, tenant_id, reg, period_code, filing_type)

    # --- Create Upload record ---
    now = datetime.now(UTC)
    upload = Upload(
        upload_id=uuid.uuid4(),
        tenant_id=tenant_id,
        filing_id=filing.filing_id,
        platform_code=_PLATFORM_CODE,
        original_filename=original_filename,
        object_storage_key=storage_key,
        content_hash=content_hash,
        byte_size=byte_size,
        status="queued",
        uploaded_at=now,
    )
    session.add(upload)
    await session.flush()

    # --- Create IngestionJob (queued) ---
    job = IngestionJob(
        job_id=uuid.uuid4(),
        tenant_id=tenant_id,
        upload_id=upload.upload_id,
        status="queued",
    )
    session.add(job)
    await session.commit()

    return UploadResponse(
        upload_id=upload.upload_id,
        job_id=job.job_id,
        platform_code=_PLATFORM_CODE,
        original_filename=original_filename,
        byte_size=byte_size,
        status=upload.status,
        uploaded_at=upload.uploaded_at,
    )


async def _get_or_create_gstin_registration(
    session: AsyncSession,
    tenant_id: uuid.UUID,
    gstin: str,
) -> GstinRegistration:
    from sqlalchemy import select

    stmt = select(GstinRegistration).where(
        GstinRegistration.tenant_id == tenant_id,
        GstinRegistration.gstin == gstin,
    )
    result = await session.execute(stmt)
    reg = result.scalar_one_or_none()
    if reg is None:
        state_code = gstin[:2]
        reg = GstinRegistration(
            tenant_id=tenant_id,
            gstin=gstin,
            state_code=state_code,
        )
        session.add(reg)
        await session.flush()
    return reg


async def _get_or_create_filing(
    session: AsyncSession,
    tenant_id: uuid.UUID,
    reg: GstinRegistration,
    period_code: str,
    filing_type: str,
) -> Filing:
    from sqlalchemy import select

    stmt = select(Filing).where(
        Filing.gstin_registration_id == reg.gstin_registration_id,
        Filing.period_code == period_code,
        Filing.filing_type == filing_type,
    )
    result = await session.execute(stmt)
    filing = result.scalar_one_or_none()
    if filing is None:
        # Derive financial year from period_code (MMYYYY)
        month = int(period_code[:2])
        year = int(period_code[2:])
        fy_start = year if month >= 4 else year - 1
        financial_year = f"{fy_start}-{str(fy_start + 1)[2:]}"

        filing = Filing(
            tenant_id=tenant_id,
            gstin_registration_id=reg.gstin_registration_id,
            period_code=period_code,
            financial_year=financial_year,
            filing_type=filing_type,
            status="draft",
        )
        session.add(filing)
        await session.flush()
    return filing
