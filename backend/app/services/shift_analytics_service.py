
from datetime import datetime

from fastapi import HTTPException

from app.services.shift_resolver_service import (
    ShiftResolverService,
)

from app.services.period_analytics_service import (
    PeriodAnalyticsService,
)


class ShiftAnalyticsService:

    def __init__(self):

        self.resolver = ShiftResolverService()
        self.analytics = PeriodAnalyticsService()

    async def calculate_shift(
        self,
        device_id,
        shift,
    ):

        if shift is None:
            raise HTTPException(
                status_code=404,
                detail="No applicable shift found",
            )

        if not shift.get("calculation_end"):
            raise HTTPException(
                status_code=400,
                detail="Shift has not started yet",
            )

        start_at = datetime.fromisoformat(
            shift["calculation_start"]
        )

        end_at = datetime.fromisoformat(
            shift["calculation_end"]
        )

        result = await self.analytics.get_summary(
            device_id=device_id,
            start_at=start_at,
            end_at=end_at,
        )

        return {
            "shift": shift,
            **result,
        }

    async def get_current(self, device_id):

        context = await self.resolver.get_context()

        return await self.calculate_shift(
            device_id,
            context["current_shift"],
        )

    async def get_previous(self, device_id):

        context = await self.resolver.get_context()

        return await self.calculate_shift(
            device_id,
            context["previous_shift"],
        )

    async def get_selected(
        self,
        device_id,
        shift_id,
        shift_date,
    ):

        shift = await self.resolver.get_selected_shift(
            shift_id,
            shift_date,
        )

        return await self.calculate_shift(
            device_id,
            shift,
        )
