import uuid

from datetime import datetime

from sqlalchemy import (
    String,
    Integer,
    Boolean,
    DateTime,
    UniqueConstraint,
    func
)

from sqlalchemy.dialects.postgresql import UUID, INET

from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class Device(Base):

    __tablename__ = "devices"

    __table_args__ = (
        UniqueConstraint(
            "ip_address",
            "port",
            "unit_id",
            name="uq_device_endpoint"
        ),
    )

    device_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4
    )

    device_name: Mapped[str] = mapped_column(
        String(100)
    )

    manufacturer: Mapped[str] = mapped_column(
        String(100)
    )

    model: Mapped[str] = mapped_column(
        String(100)
    )

    ip_address: Mapped[str] = mapped_column(
        INET
    )

    port: Mapped[int] = mapped_column(
        Integer,
        default=502
    )

    unit_id: Mapped[int] = mapped_column(
        Integer,
        default=1
    )

    protocol: Mapped[str] = mapped_column(
        String(50),
        default="Modbus TCP"
    )

    driver_id: Mapped[str] = mapped_column(
        String(100)
    )

    enabled: Mapped[bool] = mapped_column(
        Boolean,
        default=True
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now()
    )