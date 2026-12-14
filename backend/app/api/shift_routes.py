
from datetime import date

from fastapi import APIRouter

from app.schemas.shift_schema import (
    ShiftScheduleInput,
)

from app.services.shift_service import (
    ShiftService,
)
from uuid import UUID

from app.services.shift_resolver_service import (
    ShiftResolverService,
)

router = APIRouter(
    prefix="/api/shifts",
    tags=["Shift Management"],
)


service = ShiftService()
resolver = ShiftResolverService()

@router.get("/schedule")
async def get_schedule(
    target_date: date | None = None,
):

    return await service.get_schedule(
        target_date
    )


@router.post("/schedule", status_code=201)
async def save_schedule(
    payload: ShiftScheduleInput,
):

    return await service.save_schedule(
        payload
    )


@router.get("/history")
async def get_history():

    return await service.get_history()


@router.post("/validate")
async def validate_schedule(
    payload: ShiftScheduleInput,
):

    return service.validate_shifts(
        payload.shifts
    )

# =====================================
# SHIFT CONTEXT
# =====================================

@router.get("/context")
async def get_shift_context():

    return await resolver.get_context()


# =====================================
# CURRENT SHIFT
# =====================================

@router.get("/current")
async def get_current_shift():

    return await resolver.get_current_shift()


# =====================================
# PREVIOUS SHIFT
# =====================================

@router.get("/previous")
async def get_previous_shift():

    return await resolver.get_previous_shift()


# =====================================
# SHIFTS FOR SELECTED DATE
# =====================================

@router.get("/by-date")
async def get_shifts_for_date(
    shift_date: date,
):

    return await resolver.get_shifts_for_date(
        shift_date
    )


# =====================================
# SELECTED SHIFT DETAILS
# =====================================

@router.get("/selected")
async def get_selected_shift(
    shift_id: UUID,
    shift_date: date,
):

    return await resolver.get_selected_shift(
        shift_id,
        shift_date,
    )
