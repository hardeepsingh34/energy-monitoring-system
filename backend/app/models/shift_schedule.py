
import uuid

from sqlalchemy import (
    Column,
    String,
    Integer,
    Boolean,
    Date,
    DateTime,
    Time,
    ForeignKey,
    UniqueConstraint,
    CheckConstraint,
    func,
)

from sqlalchemy.dialects.postgresql import UUID

from app.database import Base


class ShiftSchedule(Base):

    __tablename__ = "shift_schedules"

    schedule_id = Column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )

    name = Column(
        String(100),
        nullable=False,
        default="Plant Shift Schedule",
    )

    revision = Column(
        Integer,
        nullable=False,
        unique=True,
    )

    timezone = Column(
        String(50),
        nullable=False,
        default="Asia/Kolkata",
    )

    effective_from = Column(
        Date,
        nullable=False,
        unique=True,
    )

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )


class ShiftDefinition(Base):

    __tablename__ = "shift_definitions"

    shift_id = Column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )

    schedule_id = Column(
        UUID(as_uuid=True),
        ForeignKey(
            "shift_schedules.schedule_id",
            ondelete="RESTRICT",
        ),
        nullable=False,
        index=True,
    )

    shift_name = Column(
        String(100),
        nullable=False,
    )

    start_time = Column(
        Time,
        nullable=False,
    )

    end_time = Column(
        Time,
        nullable=False,
    )

    enabled = Column(
        Boolean,
        nullable=False,
        default=True,
    )

    display_order = Column(
        Integer,
        nullable=False,
        default=0,
    )

    __table_args__ = (
        UniqueConstraint(
            "schedule_id",
            "shift_name",
            name="uq_schedule_shift_name",
        ),

        CheckConstraint(
            "start_time <> end_time",
            name="ck_shift_time_valid",
        ),
    )
