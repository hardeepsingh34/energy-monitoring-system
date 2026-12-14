from uuid import UUID
from datetime import datetime

from sqlalchemy import (
    String,
    Text,
    Float,
    Boolean,
    DateTime,
    ForeignKey,
    text
)

from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class Alert(Base):

    __tablename__ = "alerts"

    alert_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        primary_key=True,
        server_default=text("gen_random_uuid()")
    )

    rule_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("alert_rules.rule_id")
    )

    device_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("devices.device_id")
    )

    alert_name: Mapped[str] = mapped_column(String(150))

    parameter: Mapped[str] = mapped_column(String(100))

    message: Mapped[str] = mapped_column(Text)

    severity: Mapped[str] = mapped_column(String(20))

    trigger_value: Mapped[float | None] = mapped_column(Float)

    current_value: Mapped[float | None] = mapped_column(Float)

    threshold: Mapped[float] = mapped_column(Float)

    unit: Mapped[str | None] = mapped_column(String(20))

    data_quality: Mapped[str | None] = mapped_column(
        String(20), default="good"
    )

    status: Mapped[str] = mapped_column(
        String(20), default="active"
    )

    acknowledged: Mapped[bool] = mapped_column(
        Boolean, default=False
    )

    acknowledged_by: Mapped[str | None] = mapped_column(
        String(100)
    )

    acknowledged_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True)
    )

    triggered_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=text("NOW()")
    )

    cleared_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True)
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=text("NOW()")
    )