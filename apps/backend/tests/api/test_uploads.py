"""API tests for upload, job, and dataset endpoints.

Uses the ASGI transport with a mocked DB session (no real Postgres).
Storage is also mocked so no filesystem I/O occurs.
"""

import uuid
from pathlib import Path
from unittest.mock import AsyncMock, patch

import pytest
from httpx import AsyncClient

SAMPLE_CSV = (
    Path(__file__).parents[4] / "input_data" / "Amazon" / "MTR_B2C-MAY-2026-A2OB0I7RVV7DLG.csv"
)
TENANT_ID = str(uuid.uuid4())
SELLER_GSTIN = "27ABGFB5693P1ZN"


@pytest.fixture
def sample_csv_bytes() -> bytes:
    return SAMPLE_CSV.read_bytes()


# ---------------------------------------------------------------------------
# POST /uploads/amazon-b2c
# ---------------------------------------------------------------------------


class TestUploadValidation:
    async def test_missing_tenant_header_returns_422(
        self, client: AsyncClient, sample_csv_bytes: bytes
    ) -> None:
        response = await client.post(
            "/uploads/amazon-b2c",
            files={"file": ("test.csv", sample_csv_bytes, "text/csv")},
            data={"gstin": SELLER_GSTIN, "period_code": "052026"},
        )
        assert response.status_code == 422

    async def test_invalid_tenant_uuid_returns_401(
        self, client: AsyncClient, sample_csv_bytes: bytes
    ) -> None:
        response = await client.post(
            "/uploads/amazon-b2c",
            headers={"X-Tenant-Id": "not-a-uuid"},
            files={"file": ("test.csv", sample_csv_bytes, "text/csv")},
            data={"gstin": SELLER_GSTIN, "period_code": "052026"},
        )
        assert response.status_code == 401

    async def test_non_csv_extension_returns_422(self, client: AsyncClient) -> None:
        with patch("app.api.routes_uploads.LocalStorageBackend") as mock_cls:
            mock_cls.return_value.put = AsyncMock()
            response = await client.post(
                "/uploads/amazon-b2c",
                headers={"X-Tenant-Id": TENANT_ID},
                files={"file": ("report.xlsx", b"fake", "application/octet-stream")},
                data={"gstin": SELLER_GSTIN, "period_code": "052026"},
            )
        assert response.status_code == 422

    async def test_empty_file_returns_422(self, client: AsyncClient) -> None:
        with patch("app.api.routes_uploads.LocalStorageBackend") as mock_cls:
            mock_cls.return_value.put = AsyncMock()
            response = await client.post(
                "/uploads/amazon-b2c",
                headers={"X-Tenant-Id": TENANT_ID},
                files={"file": ("empty.csv", b"", "text/csv")},
                data={"gstin": SELLER_GSTIN, "period_code": "052026"},
            )
        assert response.status_code == 422

    async def test_valid_upload_is_accepted(
        self, client: AsyncClient, sample_csv_bytes: bytes
    ) -> None:
        """A valid file returns 202 with upload_id and job_id."""
        with patch("app.api.routes_uploads.LocalStorageBackend") as mock_cls:
            mock_cls.return_value.put = AsyncMock()
            response = await client.post(
                "/uploads/amazon-b2c",
                headers={"X-Tenant-Id": TENANT_ID},
                files={"file": ("mtr.csv", sample_csv_bytes, "text/csv")},
                data={"gstin": SELLER_GSTIN, "period_code": "052026"},
            )

        assert response.status_code == 202
        body = response.json()
        assert "upload_id" in body
        assert "job_id" in body
        assert body["platform_code"] == "amazon_b2c"
        assert body["status"] == "queued"
        assert body["original_filename"] == "mtr.csv"

    async def test_file_size_in_response(
        self, client: AsyncClient, sample_csv_bytes: bytes
    ) -> None:
        with patch("app.api.routes_uploads.LocalStorageBackend") as mock_cls:
            mock_cls.return_value.put = AsyncMock()
            response = await client.post(
                "/uploads/amazon-b2c",
                headers={"X-Tenant-Id": TENANT_ID},
                files={"file": ("mtr.csv", sample_csv_bytes, "text/csv")},
                data={"gstin": SELLER_GSTIN, "period_code": "052026"},
            )
        assert response.status_code == 202
        assert response.json()["byte_size"] == len(sample_csv_bytes)


# ---------------------------------------------------------------------------
# GET /jobs/{job_id}
# ---------------------------------------------------------------------------


class TestJobStatusEndpoint:
    async def test_unknown_job_returns_404(self, client: AsyncClient) -> None:
        response = await client.get(
            f"/jobs/{uuid.uuid4()}",
            headers={"X-Tenant-Id": TENANT_ID},
        )
        assert response.status_code == 404

    async def test_missing_tenant_header_returns_422(self, client: AsyncClient) -> None:
        response = await client.get(f"/jobs/{uuid.uuid4()}")
        assert response.status_code == 422

    async def test_invalid_job_id_returns_422(self, client: AsyncClient) -> None:
        response = await client.get(
            "/jobs/not-a-uuid",
            headers={"X-Tenant-Id": TENANT_ID},
        )
        assert response.status_code == 422


# ---------------------------------------------------------------------------
# GET /datasets/{dataset_id} and /summary
# ---------------------------------------------------------------------------


class TestDatasetEndpoints:
    async def test_unknown_dataset_returns_404(self, client: AsyncClient) -> None:
        response = await client.get(
            f"/datasets/{uuid.uuid4()}",
            headers={"X-Tenant-Id": TENANT_ID},
        )
        assert response.status_code == 404

    async def test_unknown_dataset_summary_returns_404(self, client: AsyncClient) -> None:
        response = await client.get(
            f"/datasets/{uuid.uuid4()}/summary",
            headers={"X-Tenant-Id": TENANT_ID},
        )
        assert response.status_code == 404

    async def test_missing_tenant_header_returns_422(self, client: AsyncClient) -> None:
        response = await client.get(f"/datasets/{uuid.uuid4()}")
        assert response.status_code == 422
