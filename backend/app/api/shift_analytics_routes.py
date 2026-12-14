
from datetime import date
from uuid import UUID

from fastapi import APIRouter

from app.services.shift_analytics_service import (
    ShiftAnalyticsService
)


router = APIRouter(
    prefix="/api/shift-analytics",
    tags=["Shift Analytics"]
)


service = ShiftAnalyticsService()


@router.get("/{device_id}/current")
async def get_current_shift(device_id: UUID):

    return await service.get_current(device_id)


@router.get("/{device_id}/previous")
async def get_previous_shift(device_id: UUID):

    return await service.get_previous(device_id)


@router.get("/{device_id}/selected")
async def get_selected_shift(
    device_id: UUID,
    shift_id: UUID,
    shift_date: date
):

    return await service.get_selected(
        device_id,
        shift_id,
        shift_date
    )
