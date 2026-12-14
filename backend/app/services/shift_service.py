
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from fastapi import HTTPException

from sqlalchemy import select, func, text

from app.database import AsyncSessionLocal

from app.models.shift_schedule import (
    ShiftSchedule,
    ShiftDefinition,
)


class ShiftService:

    def __init__(self):

        self.timezone_name = "Asia/Kolkata"

        self.timezone = ZoneInfo(
            self.timezone_name
        )


    def today(self):

        return datetime.now(
            self.timezone
        ).date()


    # =====================================
    # TIME UTILITIES
    # =====================================

    @staticmethod
    def to_minutes(value):

        return value.hour * 60 + value.minute


    def duration_minutes(self, start, end):

        start_minutes = self.to_minutes(start)

        end_minutes = self.to_minutes(end)

        return (
            end_minutes - start_minutes + 1440
        ) % 1440


    # =====================================
    # VALIDATE SHIFT CONFIGURATION
    # =====================================

    def validate_shifts(self, shifts):

        names = set()

        occupied = [None] * 1440

        enabled_count = 0

        for shift in shifts:

            normalized_name = (
                shift.shift_name.strip().casefold()
            )

            if normalized_name in names:

                raise HTTPException(
                    status_code=400,
                    detail=(
                        f"Duplicate shift name: "
                        f"{shift.shift_name}"
                    ),
                )

            names.add(normalized_name)

            start = self.to_minutes(
                shift.start_time
            )

            end = self.to_minutes(
                shift.end_time
            )

            if start == end:

                raise HTTPException(
                    status_code=400,
                    detail=(
                        f"{shift.shift_name}: "
                        "Start and end time cannot be equal"
                    ),
                )

            if not shift.enabled:
                continue

            enabled_count += 1

            duration = (
                end - start + 1440
            ) % 1440

            for offset in range(duration):

                minute = (start + offset) % 1440

                existing = occupied[minute]

                if existing is not None:

                    hour = minute // 60
                    mins = minute % 60

                    raise HTTPException(
                        status_code=400,
                        detail=(
                            f"{shift.shift_name} overlaps "
                            f"with {existing} at "
                            f"{hour:02d}:{mins:02d}"
                        ),
                    )

                occupied[minute] = (
                    shift.shift_name
                )

        if enabled_count == 0:

            raise HTTPException(
                status_code=400,
                detail=(
                    "At least one shift must be enabled"
                ),
            )

        covered_minutes = sum(
            value is not None
            for value in occupied
        )

        return {
            "enabled_shifts": enabled_count,
            "covered_minutes": covered_minutes,
            "uncovered_minutes": (
                1440 - covered_minutes
            ),
            "coverage_percent": round(
                covered_minutes / 1440 * 100,
                2,
            ),
        }


    # =====================================
    # SERIALIZE SHIFT
    # =====================================

    def serialize_shift(self, shift):

        duration = self.duration_minutes(
            shift.start_time,
            shift.end_time,
        )

        return {
            "shift_id": str(shift.shift_id),

            "shift_name": shift.shift_name,

            "start_time": shift.start_time.strftime(
                "%H:%M"
            ),

            "end_time": shift.end_time.strftime(
                "%H:%M"
            ),

            "duration_minutes": duration,

            "duration_hours": round(
                duration / 60,
                2,
            ),

            "overnight": (
                shift.end_time < shift.start_time
            ),

            "enabled": shift.enabled,

            "display_order": shift.display_order,
        }


    # =====================================
    # SERIALIZE SCHEDULE
    # =====================================

    async def serialize_schedule(
        self,
        session,
        schedule,
    ):

        query = (
            select(ShiftDefinition)
            .where(
                ShiftDefinition.schedule_id
                == schedule.schedule_id
            )
            .order_by(
                ShiftDefinition.display_order,
                ShiftDefinition.start_time,
            )
        )

        result = await session.scalars(query)

        shifts = result.all()

        covered_minutes = sum(
            self.duration_minutes(
                shift.start_time,
                shift.end_time,
            )
            for shift in shifts
            if shift.enabled
        )

        return {
            "configured": True,

            "schedule_id": str(
                schedule.schedule_id
            ),

            "name": schedule.name,

            "revision": schedule.revision,

            "timezone": schedule.timezone,

            "effective_from": (
                schedule.effective_from.isoformat()
            ),

            "created_at": schedule.created_at,

            "total_shifts": len(shifts),

            "coverage_percent": round(
                covered_minutes / 1440 * 100,
                2,
            ),

            "shifts": [
                self.serialize_shift(shift)
                for shift in shifts
            ],
        }


    # =====================================
    # SAVE NEW SCHEDULE VERSION
    # =====================================

    async def save_schedule(self, payload):

        validation = self.validate_shifts(
            payload.shifts
        )

        async with AsyncSessionLocal() as session:

            # Serialize concurrent schedule changes.
            # PostgreSQL releases this lock when
            # the transaction finishes.

            await session.execute(
                text(
                    "SELECT pg_advisory_xact_lock(902601)"
                )
            )

            latest = await session.scalar(
                select(ShiftSchedule)
                .order_by(
                    ShiftSchedule.revision.desc()
                )
                .limit(1)
            )

            today = self.today()

            minimum_date = (
                today + timedelta(days=1)
                if latest
                else today
            )

            if payload.effective_from < minimum_date:

                raise HTTPException(
                    status_code=400,
                    detail=(
                        "Effective date must be on or after "
                        f"{minimum_date.isoformat()}"
                    ),
                )

            if (
                latest
                and payload.effective_from
                <= latest.effective_from
            ):

                raise HTTPException(
                    status_code=400,
                    detail=(
                        "New schedule must take effect "
                        "after the latest saved schedule"
                    ),
                )

            revision = (
                latest.revision + 1
                if latest
                else 1
            )

            schedule = ShiftSchedule(
                name=payload.name.strip(),
                revision=revision,
                timezone=self.timezone_name,
                effective_from=payload.effective_from,
            )

            session.add(schedule)

            await session.flush()

            for shift in payload.shifts:

                definition = ShiftDefinition(
                    schedule_id=schedule.schedule_id,

                    shift_name=shift.shift_name,

                    start_time=shift.start_time,

                    end_time=shift.end_time,

                    enabled=shift.enabled,

                    display_order=shift.display_order,
                )

                session.add(definition)

            await session.flush()

            await session.refresh(schedule)

            response = await self.serialize_schedule(
                session,
                schedule,
            )

            await session.commit()

            response["validation"] = validation

            return response


    # =====================================
    # GET SCHEDULE FOR A DATE
    # =====================================

    async def get_schedule(self, target_date=None):

        target_date = (
            target_date or self.today()
        )

        async with AsyncSessionLocal() as session:

            query = (
                select(ShiftSchedule)
                .where(
                    ShiftSchedule.effective_from
                    <= target_date
                )
                .order_by(
                    ShiftSchedule.effective_from.desc()
                )
                .limit(1)
            )

            schedule = await session.scalar(query)

            if schedule is None:

                return {
                    "configured": False,
                    "timezone": self.timezone_name,
                    "date": target_date.isoformat(),
                    "shifts": [],
                }

            return await self.serialize_schedule(
                session,
                schedule,
            )


    # =====================================
    # GET SCHEDULE HISTORY
    # =====================================

    async def get_history(self):

        async with AsyncSessionLocal() as session:

            result = await session.scalars(
                select(ShiftSchedule)
                .order_by(
                    ShiftSchedule.revision.desc()
                )
            )

            schedules = result.all()

            return {
                "total": len(schedules),

                "schedules": [
                    {
                        "schedule_id": str(
                            schedule.schedule_id
                        ),

                        "name": schedule.name,

                        "revision": schedule.revision,

                        "timezone": schedule.timezone,

                        "effective_from": (
                            schedule.effective_from.isoformat()
                        ),

                        "created_at": schedule.created_at,
                    }
                    for schedule in schedules
                ],
            }
