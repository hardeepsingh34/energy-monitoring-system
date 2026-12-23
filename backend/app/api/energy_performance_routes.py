from uuid import UUID

from fastapi import APIRouter, Depends

from app.schemas.energy_performance_schema import (
    ProductionInput,
    EnergyBaselineInput,
)

from app.services.energy_performance_service import (
    EnergyPerformanceService,
)

from app.models.user import User

from app.core.permissions import require_permissions

from app.core.permission_constants import Permissions


router = APIRouter(
    prefix="/api/energy-performance",
    tags=["Energy Performance"],
)


service = EnergyPerformanceService()


# ==========================================
# GET ENERGY PERFORMANCE
# Permission: analytics.view
# ==========================================

@router.get("/{device_id}")
async def get_energy_performance(

    device_id: UUID,

    current_user: User = Depends(
        require_permissions(
            Permissions.ANALYTICS_VIEW
        )
    ),

):

    return await service.get_summary(
        device_id
    )


# ==========================================
# SAVE PRODUCTION
# Permission: settings.update
# ==========================================

@router.put("/{device_id}/production")
async def save_production(

    device_id: UUID,

    payload: ProductionInput,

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


# ==========================================
# SAVE ENERGY BASELINE
# Permission: settings.update
# ==========================================

@router.put("/{device_id}/baseline")
async def save_baseline(

    device_id: UUID,

    payload: EnergyBaselineInput,

    current_user: User = Depends(
        require_permissions(
            Permissions.SETTINGS_UPDATE
        )
    ),

):

    return await service.save_baseline(
        device_id,
        payload,
    )