from datetime import datetime, timedelta, timezone
from uuid import UUID

from fastapi import (
    APIRouter,
    HTTPException,
    Query,
    Depends
)

from app.services.analytics_service import AnalyticsService

from app.core.permissions import require_permissions

from app.core.permission_constants import Permissions


# ==========================================
# PROTECTED ANALYTICS ROUTER
# ==========================================

router = APIRouter(
    prefix="/api/history",
    tags=["Historical Analytics"],
    dependencies=[
        Depends(
            require_permissions(
                Permissions.ANALYTICS_VIEW
            )
        )
    ]
)

analytics_service = AnalyticsService()


# ==========================================
# SUPPORTED AGGREGATION INTERVALS
# ==========================================

INTERVAL_SECONDS = {
    "1m": 60,
    "5m": 300,
    "15m": 900,
    "30m": 1800,
    "1h": 3600,
    "2h": 7200,
    "4h": 14400,
    "1d": 86400
}


# ==========================================
# VALIDATE TIME RANGE
# ==========================================

def validate_time_range(
    start_time,
    end_time
):

    if end_time is None:

        end_time = datetime.now(timezone.utc)

    if start_time is None:

        start_time = end_time - timedelta(hours=24)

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

    if end_time - start_time > timedelta(days=366):

        raise HTTPException(
            status_code=400,
            detail="Maximum query range is 366 days"
        )

    return start_time, end_time


# ==========================================
# VALIDATE REQUESTED PARAMETERS
# ==========================================

def parse_parameters(parameters):

    names = list(dict.fromkeys(
        name.strip()
        for name in parameters.split(",")
        if name.strip()
    ))

    if not names or len(names) > 50:

        raise HTTPException(
            status_code=400,
            detail="Select between 1 and 50 parameters"
        )

    return names


# ==========================================
# HISTORICAL TRENDS
# ==========================================

@router.get("/trends")
async def get_trends(

    device_id: UUID,

    parameters: str = Query(
        default="voltage_l1",
        max_length=3000
    ),

    interval: str = "5m",

    start_time: datetime | None = None,

    end_time: datetime | None = None

):

    start_time, end_time = validate_time_range(
        start_time,
        end_time
    )

    names = parse_parameters(parameters)

    if interval not in INTERVAL_SECONDS:

        raise HTTPException(
            status_code=400,
            detail="Unsupported aggregation interval"
        )

    estimated_points = (
        (end_time - start_time).total_seconds()
        / INTERVAL_SECONDS[interval]
    )

    if estimated_points + 1 > 10000:

        raise HTTPException(
            status_code=400,
            detail="Select a larger aggregation interval"
        )

    try:

        data = await analytics_service.get_trends(
            device_id=device_id,
            parameters=names,
            start_time=start_time,
            end_time=end_time,
            interval=interval
        )

        return {
            "success": True,
            **data
        }

    except ValueError as error:

        raise HTTPException(
            status_code=400,
            detail=str(error)
        )


# ==========================================
# HISTORICAL SUMMARY
# ==========================================

@router.get("/summary")
async def get_summary(

    device_id: UUID,

    parameters: str = Query(
        default="voltage_l1",
        max_length=3000
    ),

    start_time: datetime | None = None,

    end_time: datetime | None = None

):

    start_time, end_time = validate_time_range(
        start_time,
        end_time
    )

    names = parse_parameters(parameters)

    try:

        data = await analytics_service.get_summary(
            device_id=device_id,
            parameters=names,
            start_time=start_time,
            end_time=end_time
        )

        return {
            "success": True,
            **data
        }

    except ValueError as error:

        raise HTTPException(
            status_code=400,
            detail=str(error)
        )