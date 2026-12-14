from fastapi import (
    APIRouter,
    Request,
    HTTPException,
    Query
)


router = APIRouter(
    prefix="/api/alerts",
    tags=["Alerts"]
)


@router.get("/active")
async def get_active_alerts(request: Request):

    engine = request.app.state.alert_engine

    alerts = await engine.get_active_alerts()

    return {
        "success": True,
        "total_alerts": len(alerts),
        "alerts": alerts
    }


@router.get("/history")
async def get_alert_history(
    request: Request,
    limit: int = Query(default=500, ge=1, le=5000)
):

    engine = request.app.state.alert_engine

    alerts = await engine.get_history(limit)

    return {
        "success": True,
        "total_alerts": len(alerts),
        "alerts": alerts
    }


@router.get("/summary")
async def get_alert_summary(request: Request):

    engine = request.app.state.alert_engine

    summary = await engine.get_summary()

    return {
        "success": True,
        **summary
    }


@router.get("/rules")
async def get_alert_rules(request: Request):

    engine = request.app.state.alert_engine

    rules = await engine.service.get_rules()

    return {
        "success": True,
        "total_rules": len(rules),
        "rules": rules
    }


@router.post("/{alert_id}/acknowledge")
async def acknowledge_alert(
    alert_id: str,
    request: Request
):

    engine = request.app.state.alert_engine

    alert = await engine.acknowledge_alert(alert_id)

    if alert is None:

        raise HTTPException(
            status_code=404,
            detail="Alert not found"
        )

    return {
        "success": True,
        "alert": alert
    }