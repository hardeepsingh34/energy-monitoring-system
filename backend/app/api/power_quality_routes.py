from fastapi import APIRouter, Request, Depends

from pydantic import BaseModel, Field

from app.services.dashboard_service import (
    DashboardService
)

from app.services.power_quality_service import (
    PowerQualityService
)

from app.schemas.power_quality_ranking_schema import (
    PowerQualityRankingRequest
)

from app.services.power_quality_ranking_service import (
    PowerQualityRankingService
)

from app.core.permissions import require_permissions

from app.core.permission_constants import Permissions


# ==========================================
# PROTECTED POWER QUALITY ROUTER
# ==========================================

router = APIRouter(
    prefix="/api/power-quality",
    tags=["Power Quality"],
    dependencies=[
        Depends(
            require_permissions(
                Permissions.ANALYTICS_VIEW
            )
        )
    ]
)


# ==========================================
# SERVICES
# ==========================================

service = PowerQualityService()

ranking_service = PowerQualityRankingService()


# ==========================================
# REQUEST SCHEMA
# ==========================================

class PowerQualityRequest(BaseModel):

    main_meter_id: str

    meter_ids: list[str] = Field(
        default_factory=list,
        max_length=2000
    )


# ==========================================
# POWER QUALITY SUMMARY
# ==========================================

@router.post("/summary")
async def get_power_quality(
    payload: PowerQualityRequest,
    request: Request
):

    dashboard = DashboardService(

        connection_manager=(
            request.app.state.connection_manager
        ),

        data_collector=(
            request.app.state.data_collector
        ),

        driver_registry=(
            request.app.state.driver_registry
        )
    )

    overview = dashboard.get_overview()

    return service.get_summary(
        meters=overview["meters"],
        main_meter_id=payload.main_meter_id,
        meter_ids=payload.meter_ids
    )


# ==========================================
# POWER QUALITY THRESHOLDS
# ==========================================

@router.get("/thresholds")
async def get_power_quality_thresholds():

    return {
        "thresholds": ranking_service.thresholds
    }


# ==========================================
# POWER QUALITY RANKING
# ==========================================

@router.post("/ranking")
async def get_power_quality_ranking(
    payload: PowerQualityRankingRequest,
    request: Request
):

    dashboard_service = DashboardService(

        connection_manager=(
            request.app.state.connection_manager
        ),

        data_collector=(
            request.app.state.data_collector
        ),

        driver_registry=(
            request.app.state.driver_registry
        )
    )

    overview = dashboard_service.get_overview()

    return ranking_service.get_ranking(

        meters=overview.get("meters", []),

        meter_ids=payload.meter_ids,

        limit=payload.limit,

        include_normal=payload.include_normal,

        include_unavailable=(
            payload.include_unavailable
        )
    )