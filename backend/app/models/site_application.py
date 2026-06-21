import enum
import uuid
from datetime import datetime

from sqlalchemy import DateTime, Enum, Float, ForeignKey, Index, String, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class ApplicationStatus(str, enum.Enum):
    pending = "pending"
    approved = "approved"
    rejected = "rejected"


class SiteApplication(Base):
    """商户房源: a merchant's application to open a store at a candidate location."""

    # Example rows:
    # id        | merchant_id                          | lat      | lng        | address                  | status   | created_at
    # ----------------------------------------------------------------------------------------------------------------------------------
    # 7a8b...   | 5d4e1c1a-1b2c-4a3d-9e8f-7a6b5c4d3e2f  | 37.7749  | -122.4194  | 123 Market St, SF        | pending  | 2026-01-07 12:00:00+00
    # 8b9c...   | 8c2f3a4b-5d6e-7f8a-9b0c-1d2e3f4a5b6c  | 34.0522  | -118.2437  | 456 Sunset Blvd, LA      | approved | 2026-02-16 13:20:00+00
    # 9c0d...   | a1b2c3d4-e5f6-7890-abcd-ef1234567890  | 40.7128  | -74.0060   | 789 Broadway, NYC        | rejected | 2026-03-04 08:10:00+00
    __tablename__ = "site_applications"
    __table_args__ = (
        Index("ix_site_applications_lat_lng", "lat", "lng"),
        Index("ix_site_applications_status_created", "status", "created_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    merchant_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("merchants.id"), index=True
    )
    lat: Mapped[float] = mapped_column(Float)
    lng: Mapped[float] = mapped_column(Float)
    address: Mapped[str] = mapped_column(String(512))
    status: Mapped[ApplicationStatus] = mapped_column(
        Enum(ApplicationStatus, name="application_status"),
        default=ApplicationStatus.pending,
        index=True,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), index=True
    )
