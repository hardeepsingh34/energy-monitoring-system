
from sqlalchemy import (
    Column,
    Date,
    DateTime,
    Float,
    String,
    ForeignKey,
    CheckConstraint,
    func,
)

from sqlalchemy.dialects.postgresql import UUID

from app.database import Base


class EnergyBaseline(Base):

    __tablename__ = "energy_baselines"

    device_id = Column(
        UUID(as_uuid=True),
        ForeignKey(
            "devices.device_id",
            ondelete="CASCADE",
        ),
        primary_key=True,
    )

    effective_from = Column(
        Date,
        primary_key=True,
    )

    baseline_kwh_per_mt = Column(
        Float,
        nullable=False,
    )

    remarks = Column(
        String(500),
        nullable=True,
    )

    updated_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    __table_args__ = (
        CheckConstraint(
            "baseline_kwh_per_mt > 0 "
            "AND baseline_kwh_per_mt < 'Infinity'::float8",
            name="ck_energy_baseline_valid",
        ),
    )
