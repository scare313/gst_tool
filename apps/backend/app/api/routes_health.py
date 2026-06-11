"""Health and readiness probes.

These are infrastructure endpoints only — no business logic. Kubernetes /
load balancers use /healthz for liveness and /readyz for readiness.
"""

from fastapi import APIRouter, status
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from app.config import get_settings
from app.db import check_database

router = APIRouter(tags=["health"])


class HealthResponse(BaseModel):
    """Liveness payload."""

    status: str
    service: str
    environment: str


@router.get("/healthz", response_model=HealthResponse)
async def healthz() -> HealthResponse:
    """Liveness probe — the process is up. Does not touch dependencies."""
    settings = get_settings()
    return HealthResponse(
        status="ok",
        service=settings.app_name,
        environment=settings.environment,
    )


@router.get("/readyz")
async def readyz() -> JSONResponse:
    """Readiness probe — dependencies (database) are reachable."""
    try:
        await check_database()
    except Exception:  # noqa: BLE001 - report any failure as not-ready
        return JSONResponse(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            content={"status": "unavailable", "database": "down"},
        )
    return JSONResponse(
        status_code=status.HTTP_200_OK,
        content={"status": "ready", "database": "up"},
    )
