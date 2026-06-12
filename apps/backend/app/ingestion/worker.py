"""Background worker — Postgres-backed job queue (ADR-0003, TECH_STACK.md).

Polls the ingestion_job table for 'queued' rows using SELECT … FOR UPDATE
SKIP LOCKED, so multiple workers can run safely in parallel without double-
processing.

The worker is started as an asyncio task in the FastAPI lifespan and runs
until the application shuts down.
"""

import asyncio
import logging
import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import SessionFactory
from app.ingestion.processor import process_job
from app.models.upload import IngestionJob
from app.storage import StorageBackend

log = logging.getLogger(__name__)

_POLL_INTERVAL_SECONDS = 2.0


async def run_worker(storage: StorageBackend) -> None:
    """Main worker loop. Runs indefinitely; cancelled on app shutdown."""
    log.info("Ingestion worker started")
    try:
        while True:
            try:
                await _poll_once(storage)
            except asyncio.CancelledError:
                raise
            except Exception:  # noqa: BLE001
                log.exception("Worker poll error — continuing")
            await asyncio.sleep(_POLL_INTERVAL_SECONDS)
    except asyncio.CancelledError:
        log.info("Ingestion worker stopped")


async def _poll_once(storage: StorageBackend) -> None:
    """Claim and process one queued job, if any."""
    async with SessionFactory() as session:
        job_id = await _claim_next_job(session)
        if job_id is None:
            return
    # Open a fresh session for the full job so errors roll back cleanly
    async with SessionFactory() as session:
        await process_job(job_id, session, storage)


async def _claim_next_job(session: AsyncSession) -> uuid.UUID | None:
    """Return the job_id of the next queued job (SKIP LOCKED), or None."""
    stmt = (
        select(IngestionJob.job_id)
        .where(IngestionJob.status == "queued")
        .order_by(IngestionJob.created_at)
        .limit(1)
        .with_for_update(skip_locked=True)
    )
    result = await session.execute(stmt)
    row = result.scalar_one_or_none()
    return row
