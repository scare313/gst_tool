"""FastAPI dependency providers.

Tenant context (ADR-0005): every request gets a tenant_id injected centrally.
Sprint 1 uses a plain header; Sprint 6 will replace this with JWT verification
without changing any route signature.
"""

import uuid

from fastapi import Header, HTTPException, status


async def get_tenant_id(
    x_tenant_id: str = Header(..., description="Tenant UUID (dev: pass any valid UUID)"),
) -> uuid.UUID:
    """Central tenant-context boundary for every request (ADR-0005).

    Returns the tenant UUID. Raises 401 if the header is absent or malformed.
    Sprint 6 replaces the header read with JWT claim extraction here.
    """
    try:
        return uuid.UUID(x_tenant_id)
    except (ValueError, AttributeError):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="X-Tenant-Id must be a valid UUID.",
        ) from None
