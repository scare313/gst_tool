"""Shared pytest fixtures."""

from collections.abc import AsyncIterator
from unittest.mock import AsyncMock, MagicMock

import pytest
from httpx import ASGITransport, AsyncClient

from app.db import get_session
from app.main import create_app


def _mock_session() -> MagicMock:
    """SQLAlchemy AsyncSession mock — no real DB connection required."""
    session = MagicMock()
    session.add = MagicMock()
    session.add_all = MagicMock()
    session.flush = AsyncMock()
    session.commit = AsyncMock()
    session.rollback = AsyncMock()
    # Return None by default so "object not found" paths exercise 404 logic
    session.get = AsyncMock(return_value=None)
    session.execute = AsyncMock(
        return_value=MagicMock(scalar_one_or_none=MagicMock(return_value=None))
    )
    return session


@pytest.fixture
async def client() -> AsyncIterator[AsyncClient]:
    """HTTP client bound to the ASGI app.

    The database session dependency is overridden with a mock so tests run
    without a real Postgres connection. Tests that need real DB behaviour
    (integration tests) should supply their own session fixture.
    """
    app = create_app()

    async def _mock_get_session() -> AsyncIterator[MagicMock]:
        yield _mock_session()

    app.dependency_overrides[get_session] = _mock_get_session

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac
