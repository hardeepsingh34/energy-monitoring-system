from uuid import UUID

from sqlalchemy import (
    String,
    Float,
    Boolean,
    ForeignKey,
    DateTime,
    text
)

from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column
from datetime import datetime

from app.database import Base


class AlertRule(Base):

    __tablename__ = "alert_rules"

    rule_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        primary_key=True,
        server_default=text("gen_random_uuid()")
    )

    device_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("devices.device_id"),
        nullable=False
    )

    rule_name: Mapped[str] = mapped_column(String(150))

    parameter: Mapped[str] = mapped_column(String(100))

    condition: Mapped[str] = mapped_column(String(10))

    threshold: Mapped[float] = mapped_column(Float)

    severity: Mapped[str] = mapped_column(String(20))

    activation_delay: Mapped[float] = mapped_column(
        Float, default=5
    )

    recovery_delay: Mapped[float] = mapped_column(
        Float, default=5
    )

    hysteresis: Mapped[float] = mapped_column(
        Float, default=0
    )

    enabled: Mapped[bool] = mapped_column(
        Boolean, default=False
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=text("NOW()")
    )

    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=text("NOW()"),
        onupdate=text("NOW()")
    )