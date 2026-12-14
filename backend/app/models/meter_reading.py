
import uuid
from datetime import datetime

from sqlalchemy import (
    BigInteger,
    Float,
    String,
    DateTime,
    ForeignKey,
    Index,
    text
)

from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class MeterReading(Base):

    __tablename__ = "meter_readings"

    __table_args__ = (
        Index(
            "ix_meter_readings_device_timestamp",
            "device_id",
            "timestamp"
        ),
    )

    id: Mapped[int] = mapped_column(
        BigInteger,
        primary_key=True,
        autoincrement=True
    )

    device_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("devices.device_id"),
        nullable=False
    )

    # Voltage
    voltage_l1: Mapped[float | None] = mapped_column(Float)
    voltage_l2: Mapped[float | None] = mapped_column(Float)
    voltage_l3: Mapped[float | None] = mapped_column(Float)

    # Current
    current_l1: Mapped[float | None] = mapped_column(Float)
    current_l2: Mapped[float | None] = mapped_column(Float)
    current_l3: Mapped[float | None] = mapped_column(Float)

    # Electrical parameters
    frequency: Mapped[float | None] = mapped_column(Float)
    power_factor: Mapped[float | None] = mapped_column(Float)

    # Power
    active_power: Mapped[float | None] = mapped_column(Float)
    reactive_power: Mapped[float | None] = mapped_column(Float)
    apparent_power: Mapped[float | None] = mapped_column(Float)

    # Energy
    total_energy: Mapped[float | None] = mapped_column(Float)

    # Dynamic device-specific parameters
    extra_parameters: Mapped[dict] = mapped_column(
        JSONB,
        default=dict,
        server_default=text("'{}'::jsonb"),
        nullable=False
    )

    # Measurement quality
    quality: Mapped[dict] = mapped_column(
        JSONB,
        default=dict
    )

    status: Mapped[str] = mapped_column(
        String(20)
    )

    timestamp: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False
    )
