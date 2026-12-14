
from uuid import UUID

from fastapi import APIRouter

from app.schemas.energy_performance_schema import (
    ProductionInput,
    EnergyBaselineInput,
)

from app.services.energy_performance_service import (
    EnergyPerformanceService,
)


router = APIRouter(
    prefix="/api/energy-performance",
    tags=["Energy Performance"],
)


service = EnergyPerformanceService()


@router.get("/{device_id}")
async def get_energy_performance(
    device_id: UUID,
):

    return await service.get_summary(
        device_id
    )


@router.put("/{device_id}/production")
async def save_production(
    device_id: UUID,
    payload: ProductionInput,
):

    return await service.save_production(
        device_id,
        payload,
    )


@router.put("/{device_id}/baseline")
async def save_baseline(
    device_id: UUID,
    payload: EnergyBaselineInput,
):

    return await service.save_baseline(
        device_id,
        payload,
    )
