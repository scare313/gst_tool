"""GET /datasets/{dataset_id} and GET /datasets/{dataset_id}/summary."""

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import get_session
from app.dependencies import get_tenant_id
from app.models.dataset import PlatformDataset
from app.models.upload import IngestionJob
from app.schemas.dataset import DatasetResponse, DatasetSummaryResponse

router = APIRouter(prefix="/datasets", tags=["datasets"])


@router.get(
    "/{dataset_id}",
    response_model=DatasetResponse,
    summary="Get a platform dataset",
)
async def get_dataset(
    dataset_id: uuid.UUID,
    tenant_id: Annotated[uuid.UUID, Depends(get_tenant_id)],
    session: Annotated[AsyncSession, Depends(get_session)],
) -> DatasetResponse:
    dataset = await _require_dataset(dataset_id, tenant_id, session)
    return DatasetResponse.model_validate(dataset)


@router.get(
    "/{dataset_id}/summary",
    response_model=DatasetSummaryResponse,
    summary="Upload confirmation summary (RPT-5)",
)
async def get_dataset_summary(
    dataset_id: uuid.UUID,
    tenant_id: Annotated[uuid.UUID, Depends(get_tenant_id)],
    session: Annotated[AsyncSession, Depends(get_session)],
) -> DatasetSummaryResponse:
    """Return the upload confirmation summary shown after a successful ingestion.

    Includes success/rejected record counts and the net taxable sale value.
    """
    from sqlalchemy import select

    dataset = await _require_dataset(dataset_id, tenant_id, session)

    # Fetch the associated job status for context
    stmt = select(IngestionJob).where(IngestionJob.upload_id == dataset.upload_id)
    result = await session.execute(stmt)
    job = result.scalar_one_or_none()
    job_status = job.status if job else "unknown"

    return DatasetSummaryResponse(
        dataset_id=dataset.dataset_id,
        platform_code=dataset.platform_code,
        success_records=dataset.success_records,
        rejected_records=dataset.rejected_records,
        net_or_taxable_sale=dataset.net_or_taxable_sale,
        b2c_sales=dataset.b2c_sales,
        b2b_sales=dataset.b2b_sales,
        job_status=job_status,
        parsed_at=dataset.parsed_at,
    )


async def _require_dataset(
    dataset_id: uuid.UUID,
    tenant_id: uuid.UUID,
    session: AsyncSession,
) -> PlatformDataset:
    dataset = await session.get(PlatformDataset, dataset_id)
    if dataset is None or dataset.tenant_id != tenant_id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Dataset not found.")
    return dataset
