
from uuid import UUID

from fastapi import (
    APIRouter,
    Request,
    Depends,
    Query,
    status,
)

from app.core.permissions import (
    require_permissions,
)

from app.core.permission_constants import (
    Permissions,
)

from app.services.alert_parameter_service import (
    AlertParameterService,
)

from app.services.alert_rule_service import (
    AlertRuleService,
)

from app.schemas.alert_rule import (
    AlertRuleCreate,
    AlertRuleUpdate,
    AlertRuleStatusUpdate,
    AlertRuleResponse,
    AlertRuleListResponse,
    AlertRuleActionResponse,
)


# ==========================================
# PROTECTED ROUTER
# ==========================================

router = APIRouter(

    prefix="/api/alerts/config",

    tags=["Alert Configuration"],

    dependencies=[

        Depends(

            require_permissions(
                Permissions.ALARM_CONFIGURE
            )
        )
    ],
)


# ==========================================
# SERVICE DEPENDENCIES
# ==========================================

def get_parameter_service(request: Request):

    return AlertParameterService(

        driver_registry=(
            request.app.state.driver_registry
        )
    )


def get_rule_service(request: Request):

    return AlertRuleService(

        driver_registry=(
            request.app.state.driver_registry
        )
    )


# ==========================================
# GET REGISTERED METERS
# ==========================================

@router.get("/meters")
async def get_meters(

    enabled_only: bool = Query(default=False),

    service: AlertParameterService = Depends(
        get_parameter_service
    ),
):

    return await service.get_meters(

        enabled_only=enabled_only,
    )


# ==========================================
# GET SUPPORTED METER PARAMETERS
# ==========================================

@router.get("/meters/{device_id}/parameters")
async def get_meter_parameters(

    device_id: UUID,

    service: AlertParameterService = Depends(
        get_parameter_service
    ),
):

    return await service.get_meter_parameters(
        device_id
    )


# ==========================================
# GET ALL ALERT RULES
# ==========================================

@router.get(
    "/rules",
    response_model=AlertRuleListResponse,
)
async def get_alert_rules(

    device_id: UUID | None = Query(default=None),

    enabled: bool | None = Query(default=None),

    service: AlertRuleService = Depends(
        get_rule_service
    ),
):

    return await service.get_rules(

        device_id=device_id,

        enabled=enabled,
    )


# ==========================================
# GET SINGLE ALERT RULE
# ==========================================

@router.get(
    "/rules/{rule_id}",
    response_model=AlertRuleResponse,
)
async def get_alert_rule(

    rule_id: UUID,

    service: AlertRuleService = Depends(
        get_rule_service
    ),
):

    return await service.get_rule(rule_id)


# ==========================================
# CREATE ALERT RULE
# ==========================================

@router.post(

    "/rules",

    response_model=AlertRuleResponse,

    status_code=status.HTTP_201_CREATED,
)
async def create_alert_rule(

    payload: AlertRuleCreate,

    service: AlertRuleService = Depends(
        get_rule_service
    ),
):

    return await service.create_rule(payload)


# ==========================================
# UPDATE ALERT RULE
# ==========================================

@router.patch(

    "/rules/{rule_id}",

    response_model=AlertRuleResponse,
)
async def update_alert_rule(

    rule_id: UUID,

    payload: AlertRuleUpdate,

    service: AlertRuleService = Depends(
        get_rule_service
    ),
):

    return await service.update_rule(

        rule_id,

        payload,
    )


# ==========================================
# ENABLE / DISABLE ALERT RULE
# ==========================================

@router.patch(

    "/rules/{rule_id}/status",

    response_model=AlertRuleResponse,
)
async def update_alert_rule_status(

    rule_id: UUID,

    payload: AlertRuleStatusUpdate,

    service: AlertRuleService = Depends(
        get_rule_service
    ),
):

    return await service.set_rule_status(

        rule_id,

        payload.enabled,
    )


# ==========================================
# DELETE ALERT RULE
# ==========================================

@router.delete(

    "/rules/{rule_id}",

    response_model=AlertRuleActionResponse,
)
async def delete_alert_rule(

    rule_id: UUID,

    service: AlertRuleService = Depends(
        get_rule_service
    ),
):

    return await service.delete_rule(rule_id)
