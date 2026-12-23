from datetime import datetime, timedelta, timezone
from uuid import UUID

from fastapi import (
    APIRouter,
    HTTPException,
    Query,
    Depends
)

from app.services.history_service import HistoryService

from app.core.permissions import require_permissions

from app.core.permission_constants import Permissions


# ==========================================
# PROTECTED HISTORY ROUTER
# ==========================================

router = APIRouter(
    prefix="/api/history",
    tags=["Historical Data"],
    dependencies=[
        Depends(
            require_permissions(
                Permissions.HISTORY_VIEW
            )
        )
    ]
)

history_service = HistoryService()


# ==========================================
# HISTORICAL DEVICES
# ==========================================

@router.get("/devices")
async def get_history_devices():

    devices = await history_service.get_devices()

    return {
        "success": True,
        "total_devices": len(devices),
        "devices": devices
    }


# ==========================================
# AVAILABLE PARAMETERS
# ==========================================

@router.get("/parameters")
async def get_parameters(device_id: UUID):

    parameters = await history_service.get_parameters(
        device_id
    )

    return {
        "success": True,
        "device_id": str(device_id),
        "total_parameters": len(parameters),
        "parameters": parameters
    }


# ==========================================
# HISTORICAL READINGS
# ==========================================

@router.get("/readings")
async def get_historical_readings(

    device_id: UUID,

    start_time: datetime | None = None,

    end_time: datetime | None = None,

    limit: int = Query(
        default=500,
        ge=1,
        le=5000
    ),

    before_id: int | None = Query(
        default=None,
        ge=1
    )

):

    if end_time is None:

        end_time = datetime.now(timezone.utc)

    if start_time is None:

        start_time = end_time - timedelta(hours=1)

    if (
        start_time.utcoffset() is None
        or end_time.utcoffset() is None
    ):

        raise HTTPException(
            status_code=400,
            detail="Timestamps must include a timezone"
        )

    if start_time >= end_time:

        raise HTTPException(
            status_code=400,
            detail="Invalid time range"
        )

    if end_time - start_time > timedelta(days=31):

        raise HTTPException(
            status_code=400,
            detail="Maximum raw reading range is 31 days"
        )

    data = await history_service.get_readings(
        device_id=device_id,
        start_time=start_time,
        end_time=end_time,
        limit=limit,
        before_id=before_id
    )

    return {
        "success": True,
        **data
    }