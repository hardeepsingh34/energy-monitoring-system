from uuid import UUID

from fastapi import APIRouter, Depends

from app.schemas.demand_settings_schema import (
    DemandSettingsInput
)

from app.services.demand_settings_service import (
    DemandSettingsService
)

from app.models.user import User

from app.core.permissions import require_permissions

from app.core.permission_constants import Permissions


router = APIRouter(
    prefix="/api/demand-settings",
    tags=["Demand Settings"]
)


service = DemandSettingsService()


# ==========================================
# GET DEMAND SETTINGS
# Permission: settings.view
# ==========================================

@router.get("/{device_id}")
async def get_demand_settings(

    device_id: UUID,

    current_user: User = Depends(
        require_permissions(
            Permissions.SETTINGS_VIEW
        )
    )

):

    return await service.get_settings(
        device_id
    )


# ==========================================
# CREATE OR UPDATE DEMAND SETTINGS
# Permission: settings.update
# ==========================================

@router.put("/{device_id}")
async def save_demand_settings(

    device_id: UUID,

    payload: DemandSettingsInput,

    current_user: User = Depends(
        require_permissions(
            Permissions.SETTINGS_UPDATE
        )
    )

):

    return await service.save_settings(
        device_id,
        payload
    )


# ==========================================
# DELETE DEMAND SETTINGS
# Permission: settings.update
# ==========================================

@router.delete("/{device_id}")
async def delete_demand_settings(

    device_id: UUID,

    current_user: User = Depends(
        require_permissions(
            Permissions.SETTINGS_UPDATE
        )
    )

):

    return await service.delete_settings(
        device_id
    )