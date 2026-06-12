"""Response schemas for ingestion jobs."""

import uuid
from datetime import datetime

from pydantic import BaseModel


class JobStatusResponse(BaseModel):
    job_id: uuid.UUID
    upload_id: uuid.UUID
    status: str                       # queued | running | succeeded | failed
    records_total: int | None
    records_succeeded: int | None
    records_rejected: int | None
    error_summary: dict[str, str] | None
    started_at: datetime | None
    finished_at: datetime | None
    created_at: datetime

    model_config = {"from_attributes": True}
