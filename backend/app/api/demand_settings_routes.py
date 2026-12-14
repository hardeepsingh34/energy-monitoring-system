from uuid import UUID

from fastapi import APIRouter

from app.schemas.demand_settings_schema import (
    DemandSettingsInput,
)

from app.services.demand_settings_service import (
    DemandSettingsService,
)


router = APIRouter(
    prefix="/api/demand-settings",
    tags=["Demand Settings"],
)

service = DemandSettingsService()


@router.get("/{device_id}")
async def get_demand_settings(device_id: UUID):

    return await service.get_settings(device_id)


@router.put("/{device_id}")
async def save_demand_settings(
    device_id: UUID,
    payload: DemandSettingsInput,
):

    return await service.save_settings(
        device_id,
        payload,
    )


@router.delete("/{device_id}")
async def delete_demand_settings(device_id: UUID):

    return await service.delete_settings(device_id)