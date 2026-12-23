from datetime import datetime, timedelta, timezone
from uuid import UUID
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from fastapi import (
    APIRouter,
    HTTPException,
    Query,
    Depends
)

from fastapi.responses import StreamingResponse

from app.services.export_service import ExportService

from app.core.permissions import require_permissions

from app.core.permission_constants import Permissions


# ==========================================
# PROTECTED EXPORT ROUTER
# ==========================================

router = APIRouter(
    prefix="/api/history",
    tags=["Data Export"],
    dependencies=[
        Depends(
            require_permissions(
                Permissions.REPORT_EXPORT
            )
        )
    ]
)

export_service = ExportService()


# ==========================================
# EXPORT HISTORICAL DATA
# ==========================================

@router.get("/export")
async def export_history(

    device_id: UUID,

    parameters: str | None = Query(
        default=None,
        max_length=3000
    ),

    start_time: datetime | None = None,

    end_time: datetime | None = None,

    timezone_name: str = "Asia/Kolkata",

    include_quality: bool = False

):

    try:

        ZoneInfo(timezone_name)

    except ZoneInfoNotFoundError:

        raise HTTPException(
            status_code=400,
            detail="Invalid timezone"
        )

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

    if end_time - start_time > timedelta(days=31):

        raise HTTPException(
            status_code=400,
            detail="Maximum export range is 31 days"
        )

    selected_parameters = None

    if parameters is not None:

        selected_parameters = list(dict.fromkeys(
            name.strip()
            for name in parameters.split(",")
            if name.strip()
        ))

        if (
            not selected_parameters
            or len(selected_parameters) > 50
        ):

            raise HTTPException(
                status_code=400,
                detail="Select between 1 and 50 parameters"
            )

    try:

        metadata = await export_service.get_parameters(
            device_id=device_id,
            selected_parameters=selected_parameters
        )

    except ValueError as error:

        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

    local_timezone = ZoneInfo(timezone_name)

    start_date = start_time.astimezone(
        local_timezone
    ).strftime("%Y-%m-%d")

    end_date = end_time.astimezone(
        local_timezone
    ).strftime("%Y-%m-%d")

    filename = (
        f"energy_meter_{str(device_id)[:8]}"
        f"_{start_date}_{end_date}.csv"
    )

    return StreamingResponse(

        export_service.stream_csv(
            device_id=device_id,
            parameters=metadata,
            start_time=start_time,
            end_time=end_time,
            timezone_name=timezone_name,
            include_quality=include_quality
        ),

        media_type="text/csv; charset=utf-8",

        headers={
            "Content-Disposition":
                f'attachment; filename="{filename}"',

            "Cache-Control": "no-store"
        }
    )