from datetime import datetime, timedelta, timezone
from uuid import UUID
from typing import Literal
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from fastapi import (
    APIRouter,
    HTTPException,
    Depends
)

from app.services.consumption_service import (
    ConsumptionService
)

from app.core.permissions import require_permissions

from app.core.permission_constants import Permissions


# ==========================================
# PROTECTED CONSUMPTION ROUTER
# ==========================================

router = APIRouter(
    prefix="/api/history",
    tags=["Energy Consumption"],
    dependencies=[
        Depends(
            require_permissions(
                Permissions.ANALYTICS_VIEW
            )
        )
    ]
)

consumption_service = ConsumptionService(
    max_gap_seconds=15
)


# ==========================================
# VALIDATE TIME RANGE AND TIMEZONE
# ==========================================

def validate_time_range(
    start_time,
    end_time,
    timezone_name
):

    try:

        local_timezone = ZoneInfo(timezone_name)

    except ZoneInfoNotFoundError:

        raise HTTPException(
            status_code=400,
            detail="Invalid timezone"
        )

    if end_time is None:

        end_time = datetime.now(timezone.utc)

    if end_time.utcoffset() is None:

        raise HTTPException(
            status_code=400,
            detail="End time must include a timezone"
        )

    if start_time is None:

        local_time = end_time.astimezone(
            local_timezone
        )

        start_time = local_time.replace(
            hour=0,
            minute=0,
            second=0,
            microsecond=0
        )

    if start_time.utcoffset() is None:

        raise HTTPException(
            status_code=400,
            detail="Start time must include a timezone"
        )

    start_time = start_time.astimezone(timezone.utc)
    end_time = end_time.astimezone(timezone.utc)

    if start_time >= end_time:

        raise HTTPException(
            status_code=400,
            detail="Invalid time range"
        )

    if end_time - start_time > timedelta(days=366):

        raise HTTPException(
            status_code=400,
            detail="Maximum query range is 366 days"
        )

    return start_time, end_time


# ==========================================
# ENERGY CONSUMPTION
# ==========================================

@router.get("/consumption")
async def get_consumption(

    device_id: UUID,

    start_time: datetime | None = None,

    end_time: datetime | None = None,

    timezone_name: str = "Asia/Kolkata"

):

    start_time, end_time = validate_time_range(
        start_time,
        end_time,
        timezone_name
    )

    data = await consumption_service.get_consumption(
        device_id=device_id,
        start_time=start_time,
        end_time=end_time,
        timezone=timezone_name
    )

    return {
        "success": True,
        **data
    }


# ==========================================
# ENERGY CONSUMPTION TRENDS
# ==========================================

@router.get("/consumption/trends")
async def get_consumption_trends(

    device_id: UUID,

    interval: Literal[
        "hour",
        "day",
        "week",
        "month",
        "year"
    ] = "hour",

    start_time: datetime | None = None,

    end_time: datetime | None = None,

    timezone_name: str = "Asia/Kolkata"

):

    start_time, end_time = validate_time_range(
        start_time,
        end_time,
        timezone_name
    )

    data = await consumption_service.get_consumption_trends(
        device_id=device_id,
        start_time=start_time,
        end_time=end_time,
        interval=interval,
        timezone=timezone_name
    )

    return {
        "success": True,
        **data
    }