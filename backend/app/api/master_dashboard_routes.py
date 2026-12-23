from uuid import UUID

from fastapi import APIRouter, Depends

from app.services.master_dashboard_service import (
    MasterDashboardService
)

from app.services.demand_settings_service import (
    DemandSettingsService
)

from app.core.permissions import require_permissions

from app.core.permission_constants import Permissions


# ==========================================
# PROTECTED MASTER DASHBOARD ROUTER
# ==========================================

router = APIRouter(
    prefix="/api/master-dashboard",
    tags=["Master Dashboard"],
    dependencies=[
        Depends(
            require_permissions(
                Permissions.DASHBOARD_VIEW
            )
        )
    ]
)


# ==========================================
# SERVICES
# ==========================================

service = MasterDashboardService()

settings_service = DemandSettingsService()


# ==========================================
# MASTER DASHBOARD
# ==========================================

@router.get("/{device_id}")
async def get_master_dashboard(
    device_id: UUID
):

    # Retrieve configured demand settings.

    settings = await settings_service.get_settings(
        device_id
    )

    # Retrieve master dashboard summary.

    summary = await service.get_summary(
        device_id=device_id,
        contract_demand=settings["contract_demand"]
    )

    # Retrieve demand information.

    demand = summary["demand"]

    monthly_demand = demand.get(
        "md_this_month"
    ) or {}

    maximum_demand = monthly_demand.get(
        "value"
    )

    # Attach demand settings.

    demand["settings"] = settings

    # Calculate contract demand status.

    demand["contract_status"] = (
        settings_service.calculate_status(
            maximum_demand,
            settings
        )
    )

    return summary