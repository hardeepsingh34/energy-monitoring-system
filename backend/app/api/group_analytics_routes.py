from fastapi import APIRouter, Request, Depends

from app.schemas.group_analytics_schema import (
    GroupAnalyticsRequest
)

from app.schemas.shift_group_analytics_schema import (
    ShiftGroupAnalyticsRequest
)

from app.services.group_analytics_service import (
    GroupAnalyticsService
)

from app.services.dashboard_service import (
    DashboardService
)

from app.core.permissions import require_permissions

from app.core.permission_constants import Permissions


# ==========================================
# PROTECTED GROUP ANALYTICS ROUTER
# ==========================================

router = APIRouter(
    prefix="/api/group-analytics",
    tags=["Group Analytics"],
    dependencies=[
        Depends(
            require_permissions(
                Permissions.ANALYTICS_VIEW
            )
        )
    ]
)


service = GroupAnalyticsService()


# ==========================================
# CALENDAR GROUP ANALYTICS
# ==========================================

@router.post("/summary")
async def get_group_analytics(
    payload: GroupAnalyticsRequest,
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

    return await service.get_summary(

        hierarchy_id=payload.hierarchy_id,

        root_node_id=payload.root_node_id,

        meters=overview.get("meters", []),

        top_limit=payload.top_limit
    )


# ==========================================
# SHIFT GROUP ANALYTICS
# ==========================================

@router.post("/shift")
async def get_shift_group_analytics(
    payload: ShiftGroupAnalyticsRequest
):

    return await service.get_shift_summary(

        hierarchy_id=payload.hierarchy_id,

        root_node_id=payload.root_node_id,

        shift_id=payload.shift_id,

        shift_date=payload.shift_date,

        top_limit=payload.top_limit
    )