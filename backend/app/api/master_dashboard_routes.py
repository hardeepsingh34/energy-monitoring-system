from uuid import UUID

from fastapi import APIRouter

from app.services.master_dashboard_service import (
    MasterDashboardService,
)

from app.services.demand_settings_service import (
    DemandSettingsService,
)


router = APIRouter(
    prefix="/api/master-dashboard",
    tags=["Master Dashboard"],
)

service = MasterDashboardService()

settings_service = DemandSettingsService()


@router.get("/{device_id}")
async def get_master_dashboard(device_id: UUID):

    settings = await settings_service.get_settings(
        device_id
    )

    summary = await service.get_summary(
        device_id=device_id,
        contract_demand=settings["contract_demand"],
    )

    demand = summary["demand"]

    monthly_demand = demand.get(
        "md_this_month"
    ) or {}

    maximum_demand = monthly_demand.get("value")

    demand["settings"] = settings

    demand["contract_status"] = (
        settings_service.calculate_status(
            maximum_demand,
            settings,
        )
    )

    return summary