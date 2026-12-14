
from datetime import datetime, timedelta, time
from zoneinfo import ZoneInfo

from fastapi import HTTPException

from app.services.shift_service import ShiftService


class ShiftResolverService:

    def __init__(self):

        self.timezone = ZoneInfo("Asia/Kolkata")

        self.shift_service = ShiftService()


    def now(self):

        return datetime.now(self.timezone)


    # =====================================
    # BUILD SHIFT WINDOW
    # =====================================

    def build_window(self, schedule, shift, shift_date):

        start_time = time.fromisoformat(
            shift["start_time"]
        )

        end_time = time.fromisoformat(
            shift["end_time"]
        )

        start = datetime.combine(
            shift_date,
            start_time,
            tzinfo=self.timezone,
        )

        end = datetime.combine(
            shift_date,
            end_time,
            tzinfo=self.timezone,
        )

        overnight = end_time < start_time

        if overnight:
            end += timedelta(days=1)

        return {
            "shift_id": shift["shift_id"],

            "shift_name": shift["shift_name"],

            "schedule_id": schedule["schedule_id"],

            "schedule_revision": schedule["revision"],

            "shift_date": shift_date.isoformat(),

            "start_time": shift["start_time"],

            "end_time": shift["end_time"],

            "start": start,

            "end": end,

            "overnight": overnight,
        }


    # =====================================
    # GET SHIFT WINDOWS FOR A DATE
    # =====================================

    async def get_windows(self, shift_date):

        schedule = await self.shift_service.get_schedule(
            shift_date
        )

        if not schedule.get("configured"):
            return []

        windows = []

        for shift in schedule.get("shifts", []):

            if not shift.get("enabled"):
                continue

            window = self.build_window(
                schedule,
                shift,
                shift_date,
            )

            windows.append(window)

        return sorted(
            windows,
            key=lambda item: item["start"],
        )


    # =====================================
    # CHECK SCHEDULE TRANSITIONS
    # =====================================

    def validate_windows(self, windows):

        ordered = sorted(
            windows,
            key=lambda item: item["start"],
        )

        for previous, current in zip(
            ordered,
            ordered[1:],
        ):

            if current["start"] < previous["end"]:

                raise HTTPException(
                    status_code=409,
                    detail=(
                        "Shift schedule transition conflict: "
                        f"{previous['shift_name']} "
                        f"({previous['shift_date']}) overlaps "
                        f"{current['shift_name']} "
                        f"({current['shift_date']})."
                    ),
                )


    # =====================================
    # SERIALIZE SHIFT INFORMATION
    # =====================================

    def serialize_window(self, window, now):

        start = window["start"]

        end = window["end"]

        duration_seconds = (
            end - start
        ).total_seconds()

        elapsed_seconds = max(
            0,
            min(
                duration_seconds,
                (now - start).total_seconds(),
            ),
        )

        remaining_seconds = (
            duration_seconds - elapsed_seconds
        )

        if now < start:

            status = "upcoming"

            calculation_end = None

        elif now >= end:

            status = "completed"

            calculation_end = end

        else:

            status = "active"

            calculation_end = now

        progress = (
            elapsed_seconds / duration_seconds * 100
            if duration_seconds > 0
            else 0
        )

        return {
            "shift_instance_key": (
                f"{window['shift_id']}:"
                f"{window['shift_date']}"
            ),

            "shift_id": window["shift_id"],

            "shift_name": window["shift_name"],

            "schedule_id": window["schedule_id"],

            "schedule_revision": (
                window["schedule_revision"]
            ),

            "shift_date": window["shift_date"],

            "start_time": window["start_time"],

            "end_time": window["end_time"],

            "start_at": start.isoformat(),

            "end_at": end.isoformat(),

            "calculation_start": start.isoformat(),

            "calculation_end": (
                calculation_end.isoformat()
                if calculation_end
                else None
            ),

            "overnight": window["overnight"],

            "duration_minutes": round(
                duration_seconds / 60,
                2,
            ),

            "duration_hours": round(
                duration_seconds / 3600,
                2,
            ),

            "elapsed_seconds": int(
                elapsed_seconds
            ),

            "remaining_seconds": int(
                remaining_seconds
            ),

            "progress_percent": round(
                progress,
                2,
            ),

            "status": status,

            "timezone": "Asia/Kolkata",
        }


    # =====================================
    # GET CURRENT, PREVIOUS AND NEXT SHIFT
    # =====================================

    async def get_context(self):

        now = self.now()

        today = now.date()

        windows = []

        for offset in (-2, -1, 0, 1):

            target_date = today + timedelta(
                days=offset
            )

            date_windows = await self.get_windows(
                target_date
            )

            windows.extend(date_windows)

        self.validate_windows(windows)

        windows.sort(
            key=lambda item: item["start"]
        )

        current = next(
            (
                window
                for window in windows
                if window["start"] <= now < window["end"]
            ),
            None,
        )

        completed = [
            window
            for window in windows
            if window["end"] <= now
        ]

        previous = (
            max(
                completed,
                key=lambda item: item["end"],
            )
            if completed
            else None
        )

        upcoming = [
            window
            for window in windows
            if window["start"] > now
        ]

        next_shift = (
            min(
                upcoming,
                key=lambda item: item["start"],
            )
            if upcoming
            else None
        )

        return {
            "timestamp": now.isoformat(),

            "timezone": "Asia/Kolkata",

            "status": (
                "active"
                if current
                else "no_active_shift"
            ),

            "current_shift": (
                self.serialize_window(current, now)
                if current
                else None
            ),

            "previous_shift": (
                self.serialize_window(previous, now)
                if previous
                else None
            ),

            "next_shift": (
                self.serialize_window(next_shift, now)
                if next_shift
                else None
            ),
        }


    # =====================================
    # GET CURRENT SHIFT
    # =====================================

    async def get_current_shift(self):

        context = await self.get_context()

        return {
            "timestamp": context["timestamp"],

            "status": context["status"],

            "shift": context["current_shift"],
        }


    # =====================================
    # GET PREVIOUS SHIFT
    # =====================================

    async def get_previous_shift(self):

        context = await self.get_context()

        return {
            "timestamp": context["timestamp"],

            "shift": context["previous_shift"],
        }


    # =====================================
    # GET ALL SHIFTS FOR SELECTED DATE
    # =====================================

    async def get_shifts_for_date(self, shift_date):

        now = self.now()

        windows = await self.get_windows(
            shift_date
        )

        previous = await self.get_windows(
            shift_date - timedelta(days=1)
        )

        following = await self.get_windows(
            shift_date + timedelta(days=1)
        )

        self.validate_windows(
            previous + windows + following
        )

        return {
            "shift_date": shift_date.isoformat(),

            "timezone": "Asia/Kolkata",

            "total_shifts": len(windows),

            "shifts": [
                self.serialize_window(window, now)
                for window in windows
            ],
        }


    # =====================================
    # GET SPECIFIC SHIFT
    # =====================================

    async def get_selected_shift(
        self,
        shift_id,
        shift_date,
    ):

        result = await self.get_shifts_for_date(
            shift_date
        )

        selected = next(
            (
                shift
                for shift in result["shifts"]
                if shift["shift_id"] == str(shift_id)
            ),
            None,
        )

        if selected is None:

            raise HTTPException(
                status_code=404,
                detail="Shift not found for selected date",
            )

        return selected
