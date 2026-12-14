from uuid import UUID
from datetime import datetime

from sqlalchemy import (
    BigInteger,
    String,
    Float,
    ForeignKey,
    DateTime,
    Identity,
    text
)

from sqlalchemy.dialects.postgresql import UUID as PG_UUID, JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class AlertEvent(Base):

    __tablename__ = "alert_events"

    event_id: Mapped[int] = mapped_column(
        BigInteger,
        Identity(always=True),
        primary_key=True
    )

    alert_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("alerts.alert_id")
    )

    event_type: Mapped[str] = mapped_column(String(30))

    event_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=text("NOW()")
    )

    performed_by: Mapped[str | None] = mapped_column(
        String(100)
    )

    value: Mapped[float | None] = mapped_column(Float)

    details: Mapped[dict] = mapped_column(
        JSONB,
        default=dict,
        server_default=text("'{}'::jsonb")
    )