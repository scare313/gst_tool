"""Sprint 1: create all ingestion tables.

Revision ID: 0001
Revises:
Create Date: 2026-06-12
"""
# ruff: noqa: E501  — DDL column definitions and seed-data rows are inherently long

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import JSONB, UUID

revision: str = "0001"
down_revision: str | None = None
branch_labels: Sequence[str] | None = None
depends_on: Sequence[str] | None = None


def upgrade() -> None:
    # ── Enums ────────────────────────────────────────────────────────────────
    op.execute("CREATE TYPE tenant_type_enum AS ENUM ('seller', 'accountant_firm')")
    op.execute("CREATE TYPE tenant_status_enum AS ENUM ('active', 'suspended', 'closed')")
    op.execute("CREATE TYPE user_role_enum AS ENUM ('owner', 'preparer', 'viewer')")
    op.execute("CREATE TYPE user_status_enum AS ENUM ('invited', 'active', 'disabled')")
    op.execute("CREATE TYPE filing_type_enum AS ENUM ('monthly', 'quarterly')")
    op.execute("CREATE TYPE filing_frequency_enum AS ENUM ('monthly', 'quarterly')")
    op.execute(
        "CREATE TYPE filing_status_enum AS ENUM "
        "('draft', 'importing', 'generated', 'exported', 'filed', 'locked')"
    )
    op.execute(
        "CREATE TYPE upload_status_enum AS ENUM "
        "('stored', 'queued', 'processed', 'failed', 'superseded')"
    )
    op.execute(
        "CREATE TYPE job_status_enum AS ENUM ('queued', 'running', 'succeeded', 'failed')"
    )
    op.execute("CREATE TYPE gstin_status_enum AS ENUM ('active', 'cancelled')")
    op.execute("CREATE TYPE doc_type_enum AS ENUM ('invoice', 'credit_note')")
    op.execute(
        "CREATE TYPE transaction_type_enum AS ENUM ('sale', 'return', 'refund', 'cancel')"
    )
    op.execute("CREATE TYPE supply_type_enum AS ENUM ('intra', 'inter')")
    op.execute(
        "CREATE TYPE audit_action_enum AS ENUM "
        "('create', 'update', 'delete', 'reclassify', 'generate', 'export', 'file')"
    )

    # ── Reference tables (not tenant-scoped) ────────────────────────────────
    op.create_table(
        "state_code",
        sa.Column("state_code", sa.String(2), primary_key=True),
        sa.Column("state_name", sa.String(60), nullable=False),
        sa.Column("is_union_territory", sa.Boolean(), nullable=False, server_default="false"),
    )

    op.create_table(
        "ecommerce_operator",
        sa.Column("operator_id", sa.String(15), primary_key=True),
        sa.Column("gstin", sa.String(15), nullable=False),
        sa.Column("name", sa.String(100), nullable=False),
        sa.Column("platform_code", sa.String(30), nullable=False),
        sa.UniqueConstraint("gstin", name="uq_operator_gstin"),
    )

    # ── Seed reference data ──────────────────────────────────────────────────
    op.bulk_insert(
        sa.table(
            "state_code",
            sa.column("state_code", sa.String),
            sa.column("state_name", sa.String),
            sa.column("is_union_territory", sa.Boolean),
        ),
        [
            {"state_code": "01", "state_name": "Jammu and Kashmir", "is_union_territory": True},
            {"state_code": "02", "state_name": "Himachal Pradesh", "is_union_territory": False},
            {"state_code": "03", "state_name": "Punjab", "is_union_territory": False},
            {"state_code": "04", "state_name": "Chandigarh", "is_union_territory": True},
            {"state_code": "05", "state_name": "Uttarakhand", "is_union_territory": False},
            {"state_code": "06", "state_name": "Haryana", "is_union_territory": False},
            {"state_code": "07", "state_name": "Delhi", "is_union_territory": True},
            {"state_code": "08", "state_name": "Rajasthan", "is_union_territory": False},
            {"state_code": "09", "state_name": "Uttar Pradesh", "is_union_territory": False},
            {"state_code": "10", "state_name": "Bihar", "is_union_territory": False},
            {"state_code": "11", "state_name": "Sikkim", "is_union_territory": False},
            {"state_code": "12", "state_name": "Arunachal Pradesh", "is_union_territory": False},
            {"state_code": "13", "state_name": "Nagaland", "is_union_territory": False},
            {"state_code": "14", "state_name": "Manipur", "is_union_territory": False},
            {"state_code": "15", "state_name": "Mizoram", "is_union_territory": False},
            {"state_code": "16", "state_name": "Tripura", "is_union_territory": False},
            {"state_code": "17", "state_name": "Meghalaya", "is_union_territory": False},
            {"state_code": "18", "state_name": "Assam", "is_union_territory": False},
            {"state_code": "19", "state_name": "West Bengal", "is_union_territory": False},
            {"state_code": "20", "state_name": "Jharkhand", "is_union_territory": False},
            {"state_code": "21", "state_name": "Odisha", "is_union_territory": False},
            {"state_code": "22", "state_name": "Chhattisgarh", "is_union_territory": False},
            {"state_code": "23", "state_name": "Madhya Pradesh", "is_union_territory": False},
            {"state_code": "24", "state_name": "Gujarat", "is_union_territory": False},
            {"state_code": "26", "state_name": "Dadra and Nagar Haveli and Daman and Diu", "is_union_territory": True},
            {"state_code": "27", "state_name": "Maharashtra", "is_union_territory": False},
            {"state_code": "29", "state_name": "Karnataka", "is_union_territory": False},
            {"state_code": "30", "state_name": "Goa", "is_union_territory": False},
            {"state_code": "31", "state_name": "Lakshadweep", "is_union_territory": True},
            {"state_code": "32", "state_name": "Kerala", "is_union_territory": False},
            {"state_code": "33", "state_name": "Tamil Nadu", "is_union_territory": False},
            {"state_code": "34", "state_name": "Puducherry", "is_union_territory": True},
            {"state_code": "35", "state_name": "Andaman and Nicobar Islands", "is_union_territory": True},
            {"state_code": "36", "state_name": "Telangana", "is_union_territory": False},
            {"state_code": "37", "state_name": "Andhra Pradesh", "is_union_territory": False},
            {"state_code": "38", "state_name": "Ladakh", "is_union_territory": True},
        ],
    )

    op.bulk_insert(
        sa.table(
            "ecommerce_operator",
            sa.column("operator_id", sa.String),
            sa.column("gstin", sa.String),
            sa.column("name", sa.String),
            sa.column("platform_code", sa.String),
        ),
        [
            {
                "operator_id": "27AARCM9332R1CO",
                "gstin": "27AARCM9332R1CO",
                "name": "Meesho",
                "platform_code": "meesho",
            },
            {
                "operator_id": "27AAICA3918J1CT",
                "gstin": "27AAICA3918J1CT",
                "name": "Amazon",
                "platform_code": "amazon_b2c",
            },
            {
                "operator_id": "27AACCF0683K1CS",
                "gstin": "27AACCF0683K1CS",
                "name": "Flipkart",
                "platform_code": "flipkart",
            },
        ],
    )

    # ── Tenant / user tables ─────────────────────────────────────────────────
    op.create_table(
        "tenant",
        sa.Column("tenant_id", UUID(as_uuid=True), primary_key=True),
        sa.Column("name", sa.String(255), nullable=False),
        sa.Column("type", sa.Enum("seller", "accountant_firm", name="tenant_type_enum", create_type=False), nullable=False, server_default="seller"),
        sa.Column("status", sa.Enum("active", "suspended", "closed", name="tenant_status_enum", create_type=False), nullable=False, server_default="active"),
        sa.Column("data_region", sa.String(20), nullable=False, server_default="ap-south-1"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
    )

    op.create_table(
        "app_user",
        sa.Column("user_id", UUID(as_uuid=True), primary_key=True),
        sa.Column("tenant_id", UUID(as_uuid=True), sa.ForeignKey("tenant.tenant_id"), nullable=False),
        sa.Column("email", sa.String(255), nullable=False),
        sa.Column("display_name", sa.String(255), nullable=False),
        sa.Column("role", sa.Enum("owner", "preparer", "viewer", name="user_role_enum", create_type=False), nullable=False, server_default="owner"),
        sa.Column("status", sa.Enum("invited", "active", "disabled", name="user_status_enum", create_type=False), nullable=False, server_default="active"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
    )

    # ── GSTIN registration & filing ──────────────────────────────────────────
    op.create_table(
        "gstin_registration",
        sa.Column("gstin_registration_id", UUID(as_uuid=True), primary_key=True),
        sa.Column("tenant_id", UUID(as_uuid=True), sa.ForeignKey("tenant.tenant_id"), nullable=False),
        sa.Column("gstin", sa.String(15), nullable=False),
        sa.Column("state_code", sa.String(2), nullable=False),
        sa.Column("legal_name", sa.String(255)),
        sa.Column("trade_name", sa.String(255)),
        sa.Column("default_filing_type", sa.Enum("monthly", "quarterly", name="filing_type_enum", create_type=False), nullable=False, server_default="monthly"),
        sa.Column("status", sa.Enum("active", "cancelled", name="gstin_status_enum", create_type=False), nullable=False, server_default="active"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
        sa.UniqueConstraint("tenant_id", "gstin", name="uq_gstin_per_tenant"),
    )

    op.create_table(
        "filing",
        sa.Column("filing_id", UUID(as_uuid=True), primary_key=True),
        sa.Column("tenant_id", UUID(as_uuid=True), sa.ForeignKey("tenant.tenant_id"), nullable=False),
        sa.Column("gstin_registration_id", UUID(as_uuid=True), sa.ForeignKey("gstin_registration.gstin_registration_id"), nullable=False),
        sa.Column("period_code", sa.String(6), nullable=False),
        sa.Column("financial_year", sa.String(7), nullable=False),
        sa.Column("filing_type", sa.Enum("monthly", "quarterly", name="filing_frequency_enum", create_type=False), nullable=False, server_default="monthly"),
        sa.Column("status", sa.Enum("draft", "importing", "generated", "exported", "filed", "locked", name="filing_status_enum", create_type=False), nullable=False, server_default="draft"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
        sa.UniqueConstraint("gstin_registration_id", "period_code", "filing_type", name="uq_filing_per_period"),
    )

    # ── Upload & job ──────────────────────────────────────────────────────────
    op.create_table(
        "upload",
        sa.Column("upload_id", UUID(as_uuid=True), primary_key=True),
        sa.Column("tenant_id", UUID(as_uuid=True), sa.ForeignKey("tenant.tenant_id"), nullable=False),
        sa.Column("filing_id", UUID(as_uuid=True), sa.ForeignKey("filing.filing_id"), nullable=False),
        sa.Column("platform_code", sa.String(30), nullable=False),
        sa.Column("original_filename", sa.String(500), nullable=False),
        sa.Column("object_storage_key", sa.Text(), nullable=False),
        sa.Column("content_hash", sa.String(64)),
        sa.Column("byte_size", sa.Integer(), nullable=False),
        sa.Column("status", sa.Enum("stored", "queued", "processed", "failed", "superseded", name="upload_status_enum", create_type=False), nullable=False, server_default="stored"),
        sa.Column("uploaded_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
    )

    op.create_table(
        "ingestion_job",
        sa.Column("job_id", UUID(as_uuid=True), primary_key=True),
        sa.Column("tenant_id", UUID(as_uuid=True), sa.ForeignKey("tenant.tenant_id"), nullable=False),
        sa.Column("upload_id", UUID(as_uuid=True), sa.ForeignKey("upload.upload_id"), nullable=False, unique=True),
        sa.Column("status", sa.Enum("queued", "running", "succeeded", "failed", name="job_status_enum", create_type=False), nullable=False, server_default="queued"),
        sa.Column("records_total", sa.Integer()),
        sa.Column("records_succeeded", sa.Integer()),
        sa.Column("records_rejected", sa.Integer()),
        sa.Column("error_summary", JSONB()),
        sa.Column("started_at", sa.DateTime(timezone=True)),
        sa.Column("finished_at", sa.DateTime(timezone=True)),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
    )
    # Index for the worker SKIP LOCKED poll
    op.create_index("ix_ingestion_job_queued", "ingestion_job", ["status", "created_at"])

    # ── Dataset & line items ──────────────────────────────────────────────────
    op.create_table(
        "platform_dataset",
        sa.Column("dataset_id", UUID(as_uuid=True), primary_key=True),
        sa.Column("tenant_id", UUID(as_uuid=True), sa.ForeignKey("tenant.tenant_id"), nullable=False),
        sa.Column("filing_id", UUID(as_uuid=True), sa.ForeignKey("filing.filing_id"), nullable=False),
        sa.Column("upload_id", UUID(as_uuid=True), sa.ForeignKey("upload.upload_id"), nullable=False),
        sa.Column("platform_code", sa.String(30), nullable=False),
        sa.Column("success_records", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("rejected_records", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("net_or_taxable_sale", sa.Numeric(14, 2), nullable=False, server_default="0"),
        sa.Column("b2b_sales", sa.Numeric(14, 2), nullable=False, server_default="0"),
        sa.Column("b2c_sales", sa.Numeric(14, 2), nullable=False, server_default="0"),
        sa.Column("cdnr", sa.Numeric(14, 2), nullable=False, server_default="0"),
        sa.Column("nil_rated", sa.Numeric(14, 2), nullable=False, server_default="0"),
        sa.Column("hsn_total", sa.Numeric(14, 2), nullable=False, server_default="0"),
        sa.Column("is_current", sa.Boolean(), nullable=False, server_default="true"),
        sa.Column("parsed_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
    )

    op.create_table(
        "line_item",
        sa.Column("line_item_id", UUID(as_uuid=True), primary_key=True),
        sa.Column("tenant_id", UUID(as_uuid=True), sa.ForeignKey("tenant.tenant_id"), nullable=False),
        sa.Column("filing_id", UUID(as_uuid=True), sa.ForeignKey("filing.filing_id"), nullable=False),
        sa.Column("dataset_id", UUID(as_uuid=True), sa.ForeignKey("platform_dataset.dataset_id"), nullable=False),
        sa.Column("platform_code", sa.String(30), nullable=False),
        sa.Column("doc_type", sa.Enum("invoice", "credit_note", name="doc_type_enum", create_type=False), nullable=False),
        sa.Column("transaction_type", sa.Enum("sale", "return", "refund", "cancel", name="transaction_type_enum", create_type=False), nullable=False),
        sa.Column("invoice_no", sa.String(50)),
        sa.Column("invoice_date", sa.Date()),
        sa.Column("credit_note_no", sa.String(50)),
        sa.Column("credit_note_date", sa.Date()),
        sa.Column("original_invoice_ref", sa.String(50)),
        sa.Column("buyer_gstin", sa.String(15)),
        sa.Column("buyer_name", sa.String(255)),
        sa.Column("pos_state_code", sa.String(2), nullable=False),
        sa.Column("customer_state_raw", sa.String(60)),
        sa.Column("supply_type", sa.Enum("intra", "inter", name="supply_type_enum", create_type=False), nullable=False),
        sa.Column("hsn_code", sa.String(8)),
        sa.Column("uqc", sa.String(10)),
        sa.Column("quantity", sa.Numeric(12, 3)),
        sa.Column("rate", sa.Numeric(5, 2)),
        sa.Column("taxable_value", sa.Numeric(14, 2), nullable=False, server_default="0"),
        sa.Column("igst", sa.Numeric(14, 2), nullable=False, server_default="0"),
        sa.Column("cgst", sa.Numeric(14, 2), nullable=False, server_default="0"),
        sa.Column("sgst", sa.Numeric(14, 2), nullable=False, server_default="0"),
        sa.Column("cess", sa.Numeric(14, 2), nullable=False, server_default="0"),
        sa.Column("invoice_value", sa.Numeric(14, 2), nullable=False, server_default="0"),
        sa.Column("tcs_igst", sa.Numeric(14, 2), nullable=False, server_default="0"),
        sa.Column("tcs_cgst", sa.Numeric(14, 2), nullable=False, server_default="0"),
        sa.Column("tcs_sgst", sa.Numeric(14, 2), nullable=False, server_default="0"),
        sa.Column("ecommerce_operator_gstin", sa.String(15)),
        sa.Column("source_reference", sa.Text()),
        sa.Column("is_excluded", sa.Boolean(), nullable=False, server_default="false"),
        sa.Column("is_manually_edited", sa.Boolean(), nullable=False, server_default="false"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
    )
    op.create_index("ix_line_item_dataset", "line_item", ["dataset_id"])
    op.create_index("ix_line_item_filing", "line_item", ["filing_id", "tenant_id"])

    # ── Audit log ─────────────────────────────────────────────────────────────
    op.create_table(
        "audit_log",
        sa.Column("audit_id", UUID(as_uuid=True), primary_key=True),
        sa.Column("tenant_id", UUID(as_uuid=True), sa.ForeignKey("tenant.tenant_id"), nullable=False),
        sa.Column("actor_user_id", UUID(as_uuid=True), sa.ForeignKey("app_user.user_id")),
        sa.Column("entity_type", sa.String(50), nullable=False),
        sa.Column("entity_id", UUID(as_uuid=True), nullable=False),
        sa.Column("action", sa.Enum("create", "update", "delete", "reclassify", "generate", "export", "file", name="audit_action_enum", create_type=False), nullable=False),
        sa.Column("before", JSONB()),
        sa.Column("after", JSONB()),
        sa.Column("notes", sa.Text()),
        sa.Column("occurred_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
    )
    op.create_index("ix_audit_log_entity", "audit_log", ["entity_type", "entity_id"])
    op.create_index("ix_audit_log_tenant", "audit_log", ["tenant_id", "occurred_at"])


def downgrade() -> None:
    op.drop_table("audit_log")
    op.drop_table("line_item")
    op.drop_table("platform_dataset")
    op.drop_table("ingestion_job")
    op.drop_table("upload")
    op.drop_table("filing")
    op.drop_table("gstin_registration")
    op.drop_table("app_user")
    op.drop_table("tenant")
    op.drop_table("ecommerce_operator")
    op.drop_table("state_code")

    for enum_name in [
        "audit_action_enum", "supply_type_enum", "transaction_type_enum",
        "doc_type_enum", "gstin_status_enum", "job_status_enum",
        "upload_status_enum", "filing_status_enum", "filing_frequency_enum",
        "filing_type_enum", "user_status_enum", "user_role_enum",
        "tenant_status_enum", "tenant_type_enum",
    ]:
        op.execute(f"DROP TYPE IF EXISTS {enum_name}")
