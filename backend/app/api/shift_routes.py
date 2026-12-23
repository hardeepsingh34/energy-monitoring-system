from datetime import date
from uuid import UUID

from fastapi import APIRouter, Depends

from app.schemas.shift_schema import (
    ShiftScheduleInput,
)

from app.services.shift_service import (
    ShiftService,
)

from app.services.shift_resolver_service import (
    ShiftResolverService,
)

from app.models.user import User

from app.core.permissions import require_permissions

from app.core.permission_constants import Permissions


router = APIRouter(
    prefix="/api/shifts",
    tags=["Shift Management"],
)


service = ShiftService()

resolver = ShiftResolverService()


# ==========================================
# GET SHIFT SCHEDULE
# Permission: analytics.view
# ==========================================

@router.get("/schedule")
async def get_schedule(

    target_date: date | None = None,

    current_user: User = Depends(
        require_permissions(
            Permissions.ANALYTICS_VIEW
        )
    ),

):

    return await service.get_schedule(
        target_date
    )


# ==========================================
# SAVE SHIFT SCHEDULE
# Permission: settings.update
# ==========================================

@router.post("/schedule", status_code=201)
async def save_schedule(

    payload: ShiftScheduleInput,

    current_user: User = Depends(
        require_permissions(
            Permissions.SETTINGS_UPDATE
        )
    ),

):

    return await service.save_schedule(
        payload
    )


# ==========================================
# SHIFT SCHEDULE HISTORY
# Permission: settings.view
# ==========================================

@router.get("/history")
async def get_history(

    current_user: User = Depends(
        require_permissions(
            Permissions.SETTINGS_VIEW
        )
    ),

):

    return await service.get_history()


# ==========================================
# VALIDATE SHIFT SCHEDULE
# Permission: settings.update
# ==========================================

@router.post("/validate")
async def validate_schedule(

    payload: ShiftScheduleInput,

    current_user: User = Depends(
        require_permissions(
            Permissions.SETTINGS_UPDATE
        )
    ),

):

    return service.validate_shifts(
        payload.shifts
    )


# ==========================================
# SHIFT CONTEXT
# Permission: analytics.view
# ==========================================

@router.get("/context")
async def get_shift_context(

    current_user: User = Depends(
        require_permissions(
            Permissions.ANALYTICS_VIEW
        )
    ),

):

    return await resolver.get_context()


# ==========================================
# CURRENT SHIFT
# Permission: analytics.view
# ==========================================

@router.get("/current")
async def get_current_shift(

    current_user: User = Depends(
        require_permissions(
            Permissions.ANALYTICS_VIEW
        )
    ),

):

    return await resolver.get_current_shift()


# ==========================================
# PREVIOUS SHIFT
# Permission: analytics.view
# ==========================================

@router.get("/previous")
async def get_previous_shift(

    current_user: User = Depends(
        require_permissions(
            Permissions.ANALYTICS_VIEW
        )
    ),

):

    return await resolver.get_previous_shift()


# ==========================================
# SHIFTS FOR SELECTED DATE
# Permission: analytics.view
# ==========================================

@router.get("/by-date")
async def get_shifts_for_date(

    shift_date: date,

    current_user: User = Depends(
        require_permissions(
            Permissions.ANALYTICS_VIEW
        )
    ),

):

    return await resolver.get_shifts_for_date(
        shift_date
    )


# ==========================================
# SELECTED SHIFT DETAILS
# Permission: analytics.view
# ==========================================

@router.get("/selected")
async def get_selected_shift(

    shift_id: UUID,

    shift_date: date,

    current_user: User = Depends(
        require_permissions(
            Permissions.ANALYTICS_VIEW
        )
    ),

):

    return await resolver.get_selected_shift(
        shift_id,
        shift_date,
    )