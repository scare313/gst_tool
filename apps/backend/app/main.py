"""FastAPI application factory and entrypoint."""

import asyncio
import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager, suppress

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import routes_datasets, routes_health, routes_jobs, routes_uploads
from app.config import get_settings
from app.db import engine
from app.ingestion.worker import run_worker
from app.storage import LocalStorageBackend

log = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    """Manage startup/shutdown resources."""
    settings = get_settings()
    storage = LocalStorageBackend(settings.storage_local_root)

    # Start the background ingestion worker as an asyncio task
    worker_task = asyncio.create_task(run_worker(storage), name="ingestion-worker")
    log.info("Ingestion worker task started")

    yield

    # Graceful shutdown
    worker_task.cancel()
    with suppress(asyncio.CancelledError):
        await worker_task
    await engine.dispose()


def create_app() -> FastAPI:
    """Build and configure the FastAPI application."""
    settings = get_settings()
    app = FastAPI(
        title="GST SaaS API",
        version="0.1.0",
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.include_router(routes_health.router)
    app.include_router(routes_uploads.router)
    app.include_router(routes_jobs.router)
    app.include_router(routes_datasets.router)

    return app


app = create_app()
