import uuid
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Numeric, String, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class Product(Base):
    """商户商品: a product listed by a merchant."""

    # Example rows:
    # id        | merchant_id                          | name              | category  | price  | created_at
    # ------------------------------------------------------------------------------------------------------------
    # 4d5e...   | 5d4e1c1a-1b2c-4a3d-9e8f-7a6b5c4d3e2f  | Kung Pao Chicken  | entree    | 12.50  | 2026-01-06 10:00:00+00
    # 5e6f...   | 8c2f3a4b-5d6e-7f8a-9b0c-1d2e3f4a5b6c  | Bottled Water      | beverage | 1.25   | 2026-02-15 09:30:00+00
    # 6f7a...   | a1b2c3d4-e5f6-7890-abcd-ef1234567890  | Egg Tart           | bakery    | 2.00   | 2026-03-03 07:45:00+00
    __tablename__ = "products"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    merchant_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("merchants.id"), index=True
    )
    name: Mapped[str] = mapped_column(String(255))
    category: Mapped[str] = mapped_column(String(128), index=True)
    price: Mapped[float] = mapped_column(Numeric(10, 2))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), index=True
    )
