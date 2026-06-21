import enum
import uuid
from datetime import datetime

from sqlalchemy import DateTime, Enum, ForeignKey, String, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class MerchantInfoStatus(str, enum.Enum):
    pending = "pending"
    approved = "approved"
    rejected = "rejected"


class MerchantInfoForm(Base):
    """商户信息: a merchant's business registration/info submission."""

    # Example rows:
    # id        | merchant_id                          | business_name | license_no   | contact            | status   | created_at
    # ----------------------------------------------------------------------------------------------------------------------------------
    # 1a2b...   | 5d4e1c1a-1b2c-4a3d-9e8f-7a6b5c4d3e2f  | Golden Wok    | LIC-2026-001 | wei@goldenwok.com  | approved | 2026-01-05 09:15:00+00
    # 2b3c...   | 8c2f3a4b-5d6e-7f8a-9b0c-1d2e3f4a5b6c  | Bright Mart   | LIC-2026-014 | li@brightmart.com  | pending  | 2026-02-14 16:42:10+00
    # 3c4d...   | a1b2c3d4-e5f6-7890-abcd-ef1234567890  | Lotus Bakery  | LIC-2026-027 | sue@lotus.com      | rejected | 2026-03-02 11:10:05+00
    __tablename__ = "merchant_info_forms"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    merchant_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("merchants.id"), index=True
    )
    business_name: Mapped[str] = mapped_column(String(255))
    license_no: Mapped[str] = mapped_column(String(64))
    contact: Mapped[str] = mapped_column(String(255))
    status: Mapped[MerchantInfoStatus] = mapped_column(
        Enum(MerchantInfoStatus, name="merchant_info_status"),
        default=MerchantInfoStatus.pending,
        index=True,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), index=True
    )
