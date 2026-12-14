
from datetime import date
from uuid import UUID

from fastapi import APIRouter

from app.schemas.shift_performance_schema import (
    ShiftProductionInput,
)

from app.services.shift_performance_service import (
    ShiftPerformanceService,
)


router = APIRouter(

    prefix="/api/shift-performance",

    tags=["Shift Performance"],
)


service = ShiftPerformanceService()


@router.get("/{device_id}/current")
async def get_current_performance(
    device_id: UUID,
):

    return await service.get_current(
        device_id
    )


@router.get("/{device_id}/previous")
async def get_previous_performance(
    device_id: UUID,
):

    return await service.get_previous(
        device_id
    )


@router.get("/{device_id}/selected")
async def get_selected_performance(
    device_id: UUID,
    shift_id: UUID,
    shift_date: date,
):

    return await service.get_selected(

        device_id,

        shift_id,

        shift_date,
    )


@router.put("/{device_id}/production")
async def save_shift_production(
    device_id: UUID,
    payload: ShiftProductionInput,
):

    return await service.save_production(

        device_id,

        payload,
    )
