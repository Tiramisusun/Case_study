import uuid
from datetime import datetime

from sqlalchemy import DateTime, String, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class Merchant(Base):
    # Example rows:
    # id                                    | name          | created_at
    # ----------------------------------------------------------------------------
    # 5d4e1c1a-1b2c-4a3d-9e8f-7a6b5c4d3e2f   | Golden Wok     | 2026-01-05 09:12:00+00
    # 8c2f3a4b-5d6e-7f8a-9b0c-1d2e3f4a5b6c   | Bright Mart    | 2026-02-14 16:40:22+00
    # a1b2c3d4-e5f6-7890-abcd-ef1234567890   | Lotus Bakery   | 2026-03-02 11:05:47+00
    __tablename__ = "merchants"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    name: Mapped[str] = mapped_column(String(255))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), index=True
    )

