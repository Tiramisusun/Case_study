import uuid
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, String, func
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class Report(Base):
    """商户报表: a periodic report submitted by a merchant."""

    # Example rows:
    # id        | merchant_id                          | period   | metrics                                     | created_at
    # --------------------------------------------------------------------------------------------------------------------------
    # 0d1e...   | 5d4e1c1a-1b2c-4a3d-9e8f-7a6b5c4d3e2f  | 2026-01  | {"revenue": 18500.0, "orders": 420}         | 2026-02-01 06:00:00+00
    # 1e2f...   | 8c2f3a4b-5d6e-7f8a-9b0c-1d2e3f4a5b6c  | 2026-02  | {"revenue": 9320.5, "orders": 210}          | 2026-03-01 06:00:00+00
    # 2f3a...   | a1b2c3d4-e5f6-7890-abcd-ef1234567890  | 2026-02  | {"revenue": 4110.0, "orders": 95}           | 2026-03-01 06:05:00+00
    __tablename__ = "reports"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    merchant_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("merchants.id"), index=True
    )
    period: Mapped[str] = mapped_column(String(32), index=True)
    metrics: Mapped[dict] = mapped_column(JSONB, default=dict)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), index=True
    )
