"""Object storage abstraction (ADR-0007).

Production: swap LocalStorageBackend for S3StorageBackend.
The interface is intentionally narrow — store and retrieve bytes only.
"""

import hashlib
import os
import uuid
from abc import ABC, abstractmethod
from pathlib import Path

import aiofiles
import aiofiles.os


class StorageBackend(ABC):
    @abstractmethod
    async def put(self, key: str, data: bytes) -> None:
        """Write data under key."""

    @abstractmethod
    async def get(self, key: str) -> bytes:
        """Read data at key."""

    @abstractmethod
    async def delete(self, key: str) -> None:
        """Remove key."""


class LocalStorageBackend(StorageBackend):
    """Filesystem-backed storage for local development."""

    def __init__(self, root: str) -> None:
        self._root = Path(root)

    async def put(self, key: str, data: bytes) -> None:
        dest = self._root / key
        await aiofiles.os.makedirs(str(dest.parent), exist_ok=True)
        async with aiofiles.open(dest, "wb") as fh:
            await fh.write(data)

    async def get(self, key: str) -> bytes:
        async with aiofiles.open(self._root / key, "rb") as fh:
            return await fh.read()

    async def delete(self, key: str) -> None:
        path = self._root / key
        if await aiofiles.os.path.exists(str(path)):
            os.remove(path)


def make_storage_key(tenant_id: uuid.UUID, platform: str, filename: str) -> str:
    """Build a tenant-partitioned storage key for a raw upload."""
    safe_filename = Path(filename).name
    return f"uploads/{tenant_id}/{platform}/{uuid.uuid4()}_{safe_filename}"


def sha256_hex(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()
