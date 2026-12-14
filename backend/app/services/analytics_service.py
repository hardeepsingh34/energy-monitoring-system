
from sqlalchemy import (
    select,
    func,
    cast,
    Float,
    case,
    and_,
    literal_column
)

from app.database import AsyncSessionLocal
from app.models.meter_reading import MeterReading
from app.services.history_service import HistoryService


class AnalyticsService:

    INTERVALS = {
        "1m": "1 minute",
        "5m": "5 minutes",
        "15m": "15 minutes",
        "30m": "30 minutes",
        "1h": "1 hour",
        "2h": "2 hours",
        "4h": "4 hours",
        "1d": "1 day"
    }

    def __init__(self):

        self.history_service = HistoryService()

    async def validate_parameters(
        self,
        device_id,
        parameters
    ):

        available = (
            await self.history_service.get_parameters(
                device_id
            )
        )

        metadata = {
            item["name"]: item
            for item in available
        }

        invalid = [
            name
            for name in parameters
            if name not in metadata
        ]

        if invalid:

            raise ValueError(
                "Unsupported parameters: "
                + ", ".join(invalid)
            )

        return {
            name: metadata[name]
            for name in parameters
        }

    def get_value_expression(self, parameter):

        if parameter in HistoryService.PARAMETERS:

            value = getattr(
                MeterReading,
                parameter
            )

            quality = MeterReading.quality[
                parameter
            ].astext

        else:

            reading = MeterReading.extra_parameters[
                parameter
            ]

            value = cast(
                reading["value"].astext,
                Float
            )

            quality = reading["quality"].astext

        return case(
            (
                and_(
                    MeterReading.status == "online",
                    quality == "good"
                ),
                value
            ),
            else_=None
        )

    async def get_trends(
        self,
        device_id,
        parameters,
        start_time,
        end_time,
        interval="5m"
    ):

        metadata = await self.validate_parameters(
            device_id,
            parameters
        )

        if interval not in self.INTERVALS:

            raise ValueError("Invalid interval")

        interval_sql = literal_column(
            f"INTERVAL '{self.INTERVALS[interval]}'"
        )

        bucket = func.date_bin(
            interval_sql,
            MeterReading.timestamp,
            literal_column(
                "TIMESTAMPTZ '2000-01-01 00:00:00+00'"
            )
        ).label("bucket")

        columns = [bucket]

        for parameter in parameters:

            value = self.get_value_expression(
                parameter
            )

            columns.extend([
                func.avg(value).label(
                    f"{parameter}_avg"
                ),
                func.min(value).label(
                    f"{parameter}_min"
                ),
                func.max(value).label(
                    f"{parameter}_max"
                ),
                func.count(value).label(
                    f"{parameter}_count"
                )
            ])

        statement = (
            select(*columns)
            .where(
                MeterReading.device_id == device_id,
                MeterReading.timestamp >= start_time,
                MeterReading.timestamp < end_time
            )
            .group_by(bucket)
            .order_by(bucket)
        )

        async with AsyncSessionLocal() as session:

            result = await session.execute(
                statement
            )

            rows = result.mappings().all()

        points = []

        for row in rows:

            point = {
                "timestamp": row["bucket"].isoformat(),
                "parameters": {}
            }

            for parameter in parameters:

                point["parameters"][parameter] = {
                    "avg": row[f"{parameter}_avg"],
                    "min": row[f"{parameter}_min"],
                    "max": row[f"{parameter}_max"],
                    "count": row[f"{parameter}_count"]
                }

            points.append(point)

        return {
            "device_id": str(device_id),
            "start_time": start_time.isoformat(),
            "end_time": end_time.isoformat(),
            "interval": interval,
            "total_points": len(points),
            "parameters": metadata,
            "points": points
        }

    async def get_summary(
        self,
        device_id,
        parameters,
        start_time,
        end_time
    ):

        metadata = await self.validate_parameters(
            device_id,
            parameters
        )

        columns = [
            func.count(MeterReading.id).label(
                "total_records"
            )
        ]

        for parameter in parameters:

            value = self.get_value_expression(
                parameter
            )

            columns.extend([
                func.avg(value).label(
                    f"{parameter}_avg"
                ),
                func.min(value).label(
                    f"{parameter}_min"
                ),
                func.max(value).label(
                    f"{parameter}_max"
                ),
                func.count(value).label(
                    f"{parameter}_count"
                )
            ])

        statement = select(*columns).where(
            MeterReading.device_id == device_id,
            MeterReading.timestamp >= start_time,
            MeterReading.timestamp < end_time
        )

        async with AsyncSessionLocal() as session:

            result = await session.execute(
                statement
            )

            row = result.mappings().one()

        summary = {}

        for parameter in parameters:

            summary[parameter] = {
                "unit": metadata[parameter]["unit"],
                "minimum": row[f"{parameter}_min"],
                "maximum": row[f"{parameter}_max"],
                "average": row[f"{parameter}_avg"],
                "valid_records": row[
                    f"{parameter}_count"
                ],
                "total_records": row["total_records"]
            }

        return {
            "device_id": str(device_id),
            "start_time": start_time.isoformat(),
            "end_time": end_time.isoformat(),
            "total_records": row["total_records"],
            "summary": summary
        }
