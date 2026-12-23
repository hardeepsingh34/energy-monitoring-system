from fastapi import (
    APIRouter,
    Request,
    HTTPException,
    Depends
)

from app.services.dashboard_service import DashboardService

from app.core.permissions import require_permissions

from app.core.permission_constants import Permissions


# ==========================================
# PROTECTED DASHBOARD ROUTER
# ==========================================

router = APIRouter(
    prefix="/api/dashboard",
    tags=["Dashboard"],
    dependencies=[
        Depends(
            require_permissions(
                Permissions.DASHBOARD_VIEW
            )
        )
    ]
)


# ==========================================
# DASHBOARD SERVICE
# ==========================================

def get_dashboard_service(request: Request):

    return DashboardService(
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


# ==========================================
# DASHBOARD OVERVIEW
# ==========================================

@router.get("/overview")
async def get_dashboard_overview(
    request: Request
):

    service = get_dashboard_service(request)

    return service.get_overview()


# ==========================================
# DASHBOARD PARAMETERS
# ==========================================

@router.get("/parameters")
async def get_dashboard_parameters(
    request: Request
):

    service = get_dashboard_service(request)

    return {
        "success": True,
        **service.get_parameter_metadata()
    }


# ==========================================
# INDIVIDUAL METER DASHBOARD
# ==========================================

@router.get("/meters/{device_id}")
async def get_dashboard_meter(
    device_id: str,
    request: Request
):

    service = get_dashboard_service(request)

    meter = service.get_meter(device_id)

    if meter is None:

        raise HTTPException(
            status_code=404,
            detail="Meter not found"
        )

    return {
        "success": True,
        "meter": meter
    }