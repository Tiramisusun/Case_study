import enum
import uuid
from datetime import datetime

from sqlalchemy import DateTime, Enum, Index, String, Text, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class FormType(str, enum.Enum):
    site_application = "site_application"
    merchant_info = "merchant_info"
    product = "product"
    report = "report"


class SubmissionLog(Base):
    """埋点: one row per submission attempt, across all 4 form types, for success-rate stats."""

    # Example rows:
    # id        | form_type        | merchant_id                          | success | error_message              | created_at
    # ------------------------------------------------------------------------------------------------------------------------
    # 9f1a...   | site_application | 5d4e1c1a-1b2c-4a3d-9e8f-7a6b5c4d3e2f  | true    | null                        | 2026-03-02 11:06:00+00
    # 4b2e...   | merchant_info    | 8c2f3a4b-5d6e-7f8a-9b0c-1d2e3f4a5b6c  | false   | "license_no already used"  | 2026-03-03 08:21:10+00
    # 7c3d...   | product          | a1b2c3d4-e5f6-7890-abcd-ef1234567890  | true    | null                        | 2026-03-04 14:55:32+00
    __tablename__ = "submission_logs"
    __table_args__ = (
        Index("ix_submission_logs_type_success_created", "form_type", "success", "created_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    form_type: Mapped[FormType] = mapped_column(Enum(FormType, name="form_type"), index=True)
    merchant_id: Mapped[str] = mapped_column(String(64), index=True)
    success: Mapped[bool] = mapped_column(default=True, index=True)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), index=True
    )
