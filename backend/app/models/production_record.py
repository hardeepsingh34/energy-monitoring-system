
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


class ProductionRecord(Base):

    __tablename__ = "production_records"

    device_id = Column(
        UUID(as_uuid=True),
        ForeignKey(
            "devices.device_id",
            ondelete="CASCADE",
        ),
        primary_key=True,
    )

    production_date = Column(
        Date,
        primary_key=True,
    )

    production_mt = Column(
        Float,
        nullable=False,
    )

    source = Column(
        String(30),
        nullable=False,
        default="manual",
    )

    remarks = Column(
        String(500),
        nullable=True,
    )

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    updated_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    __table_args__ = (
        CheckConstraint(
            "production_mt >= 0 "
            "AND production_mt < 'Infinity'::float8",
            name="ck_production_mt_valid",
        ),
    )
