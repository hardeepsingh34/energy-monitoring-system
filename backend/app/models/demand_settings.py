from datetime import datetime
from uuid import UUID

from sqlalchemy import (
    Float,
    DateTime,
    ForeignKey,
    CheckConstraint,
    func,
)

from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class DemandSettings(Base):

    __tablename__ = "demand_settings"

    device_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey(
            "devices.device_id",
            ondelete="CASCADE"
        ),
        primary_key=True,
    )

    contract_demand: Mapped[float] = mapped_column(
        Float,
        nullable=False,
    )

    warning_percent: Mapped[float] = mapped_column(
        Float,
        nullable=False,
        default=80.0,
    )

    critical_percent: Mapped[float] = mapped_column(
        Float,
        nullable=False,
        default=95.0,
    )

    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    __table_args__ = (
        CheckConstraint(
            "contract_demand > 0 AND "
            "contract_demand < 'Infinity'::float8",
            name="ck_contract_demand_positive",
        ),
        CheckConstraint(
            "warning_percent > 0 AND warning_percent < 100",
            name="ck_demand_warning_percent",
        ),
        CheckConstraint(
            "critical_percent > warning_percent "
            "AND critical_percent <= 100",
            name="ck_demand_critical_percent",
        ),
    )