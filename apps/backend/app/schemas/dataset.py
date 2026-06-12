"""Response schemas for platform datasets."""

import uuid
from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel


class DatasetResponse(BaseModel):
    dataset_id: uuid.UUID
    filing_id: uuid.UUID
    platform_code: str
    success_records: int
    rejected_records: int
    net_or_taxable_sale: Decimal
    b2b_sales: Decimal
    b2c_sales: Decimal
    is_current: bool
    parsed_at: datetime

    model_config = {"from_attributes": True}


class DatasetSummaryResponse(BaseModel):
    """Upload confirmation summary shown to the user after ingestion (RPT-5)."""

    dataset_id: uuid.UUID
    platform_code: str
    success_records: int
    rejected_records: int
    net_or_taxable_sale: Decimal
    b2c_sales: Decimal
    b2b_sales: Decimal
    job_status: str
    parsed_at: datetime

    model_config = {"from_attributes": True}
