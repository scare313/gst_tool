"""Reference / lookup tables (shared, not tenant-scoped)."""

from sqlalchemy import Boolean, String
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base


class StateCode(Base):
    """India GST state/UT codes — the POS mapping table."""

    __tablename__ = "state_code"

    state_code: Mapped[str] = mapped_column(String(2), primary_key=True)
    state_name: Mapped[str] = mapped_column(String(60), nullable=False)
    is_union_territory: Mapped[bool] = mapped_column(Boolean, default=False)


class EcommerceOperator(Base):
    """Known e-commerce operators (section 14, u/s 52)."""

    __tablename__ = "ecommerce_operator"

    operator_id: Mapped[str] = mapped_column(String(15), primary_key=True)  # GSTIN as PK
    gstin: Mapped[str] = mapped_column(String(15), nullable=False, unique=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    platform_code: Mapped[str] = mapped_column(String(30), nullable=False)
