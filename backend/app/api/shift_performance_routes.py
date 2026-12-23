from datetime import date
from uuid import UUID

from fastapi import APIRouter, Depends

from app.schemas.shift_performance_schema import (
    ShiftProductionInput,
)

from app.services.shift_performance_service import (
    ShiftPerformanceService,
)

from app.models.user import User

from app.core.permissions import require_permissions

from app.core.permission_constants import Permissions


router = APIRouter(
    prefix="/api/shift-performance",
    tags=["Shift Performance"],
)


service = ShiftPerformanceService()


# ==========================================
# CURRENT SHIFT PERFORMANCE
# Permission: analytics.view
# ==========================================

@router.get("/{device_id}/current")
async def get_current_performance(

    device_id: UUID,

    current_user: User = Depends(
        require_permissions(
            Permissions.ANALYTICS_VIEW
        )
    ),

):

    return await service.get_current(
        device_id
    )


# ==========================================
# PREVIOUS SHIFT PERFORMANCE
# Permission: analytics.view
# ==========================================

@router.get("/{device_id}/previous")
async def get_previous_performance(

    device_id: UUID,

    current_user: User = Depends(
        require_permissions(
            Permissions.ANALYTICS_VIEW
        )
    ),

):

    return await service.get_previous(
        device_id
    )


# ==========================================
# SELECTED SHIFT PERFORMANCE
# Permission: analytics.view
# ==========================================

@router.get("/{device_id}/selected")
async def get_selected_performance(

    device_id: UUID,

    shift_id: UUID,

    shift_date: date,

    current_user: User = Depends(
        require_permissions(
            Permissions.ANALYTICS_VIEW
        )
    ),

):

    return await service.get_selected(
        device_id,
        shift_id,
        shift_date,
    )


# ==========================================
# SAVE SHIFT PRODUCTION
# Permission: settings.update
# ==========================================

@router.put("/{device_id}/production")
async def save_shift_production(

    device_id: UUID,

    payload: ShiftProductionInput,

    current_user: User = Depends(
        require_permissions(
            Permissions.SETTINGS_UPDATE
        )
    ),

):

    return await service.save_production(
        device_id,
        payload,
    )