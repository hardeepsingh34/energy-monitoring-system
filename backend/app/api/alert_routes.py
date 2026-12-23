from fastapi import (
    APIRouter,
    Request,
    HTTPException,
    Query,
    Depends
)

from app.models.user import User

from app.core.permissions import require_permissions

from app.core.permission_constants import Permissions
from uuid import UUID

router = APIRouter(
    prefix="/api/alerts",
    tags=["Alerts"]
)


# ==========================================
# ACTIVE ALERTS
# Permission: alarm.view
# ==========================================

@router.get("/active")
async def get_active_alerts(

    request: Request,

    current_user: User = Depends(
        require_permissions(
            Permissions.ALARM_VIEW
        )
    )

):

    engine = request.app.state.alert_engine

    alerts = await engine.get_active_alerts()

    return {
        "success": True,
        "total_alerts": len(alerts),
        "alerts": alerts
    }


# ==========================================
# ALERT HISTORY
# Permission: alarm.view
# ==========================================

@router.get("/history")
async def get_alert_history(

    request: Request,

    limit: int = Query(
        default=500,
        ge=1,
        le=5000
    ),

    current_user: User = Depends(
        require_permissions(
            Permissions.ALARM_VIEW
        )
    )

):

    engine = request.app.state.alert_engine

    alerts = await engine.get_history(limit)

    return {
        "success": True,
        "total_alerts": len(alerts),
        "alerts": alerts
    }


# ==========================================
# ALERT SUMMARY
# Permission: alarm.view
# ==========================================

@router.get("/summary")
async def get_alert_summary(

    request: Request,

    current_user: User = Depends(
        require_permissions(
            Permissions.ALARM_VIEW
        )
    )

):

    engine = request.app.state.alert_engine

    summary = await engine.get_summary()

    return {
        "success": True,
        **summary
    }


# ==========================================
# ALERT RULES
# Permission: alarm.view
# ==========================================

@router.get("/rules")
async def get_alert_rules(

    request: Request,

    current_user: User = Depends(
        require_permissions(
            Permissions.ALARM_VIEW
        )
    )

):

    engine = request.app.state.alert_engine

    rules = await engine.service.get_rules()

    return {
        "success": True,
        "total_rules": len(rules),
        "rules": rules
    }


# ==========================================
# ACKNOWLEDGE ALERT
# Permission: alarm.configure
# ==========================================
# ==========================================
# ACKNOWLEDGE ALERT
# Permission: alarm.configure
# ==========================================

@router.post("/{alert_id}/acknowledge")
async def acknowledge_alert(

    alert_id: UUID,

    request: Request,

    current_user: User = Depends(
        require_permissions(
            Permissions.ALARM_CONFIGURE
        )
    ),

):

    engine = request.app.state.alert_engine

    alert = await engine.acknowledge_alert(

        str(alert_id),

        user_id=current_user.id,

        username=current_user.username,

    )

    if alert is None:

        raise HTTPException(
            status_code=404,
            detail="Alert not found",
        )

    return {
        "success": True,
        "alert": alert,
    }

   