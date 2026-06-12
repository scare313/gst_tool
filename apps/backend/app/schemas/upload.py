"""Request/response schemas for the uploads API."""

import uuid
from datetime import datetime

from pydantic import BaseModel


class UploadResponse(BaseModel):
    upload_id: uuid.UUID
    job_id: uuid.UUID
    platform_code: str
    original_filename: str
    byte_size: int
    status: str
    uploaded_at: datetime

    model_config = {"from_attributes": True}
