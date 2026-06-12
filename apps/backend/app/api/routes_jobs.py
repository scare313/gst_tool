"""GET /jobs/{job_id} — ingestion job status polling."""

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import get_session
from app.dependencies import get_tenant_id
from app.models.upload import IngestionJob
from app.schemas.job import JobStatusResponse

router = APIRouter(prefix="/jobs", tags=["jobs"])


@router.get(
    "/{job_id}",
    response_model=JobStatusResponse,
    summary="Poll ingestion job status",
)
async def get_job(
    job_id: uuid.UUID,
    tenant_id: Annotated[uuid.UUID, Depends(get_tenant_id)],
    session: Annotated[AsyncSession, Depends(get_session)],
) -> JobStatusResponse:
    """Return the current status and result counts for an ingestion job.

    The client polls this endpoint after submitting an upload.
    status=succeeded means the dataset is ready.
    """
    job = await session.get(IngestionJob, job_id)
    if job is None or job.tenant_id != tenant_id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Job not found.")

    return JobStatusResponse.model_validate(job)
