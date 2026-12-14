
import csv
import io
import math

from zoneinfo import ZoneInfo

from sqlalchemy import select

from app.database import AsyncSessionLocal
from app.models.meter_reading import MeterReading
from app.services.history_service import HistoryService
from app.services.dashboard_service import DashboardService


class ExportService:

    def __init__(self):

        self.history_service = HistoryService()

    async def get_parameters(
        self,
        device_id,
        selected_parameters=None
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

        if not metadata:

            raise ValueError(
                "No historical parameters available"
            )

        if not selected_parameters:

            # Use the same parameter order
            # as the live dashboard.

            names = [
                name
                for name in DashboardService.PARAMETERS
                if name in metadata
            ]

            names.extend(
                sorted(set(metadata) - set(names))
            )

        else:

            names = list(dict.fromkeys(
                selected_parameters
            ))

        invalid = [
            name
            for name in names
            if name not in metadata
        ]

        if invalid:

            raise ValueError(
                "Unsupported parameters: "
                + ", ".join(invalid)
            )

        return [
            metadata[name]
            for name in names
        ]

    def get_parameter_label(self, parameter):

        name = parameter["name"]

        config = DashboardService.PARAMETERS.get(name)

        if config:

            label = config[0]

        else:

            label = name.replace("_", " ").title()

        unit = parameter.get("unit", "")

        return (
            f"{label} ({unit})"
            if unit
            else label
        )

    def get_parameter_value(self, row, parameter):

        if parameter in HistoryService.PARAMETERS:

            value = getattr(
                row,
                parameter,
                None
            )

            quality = (row.quality or {}).get(
                parameter,
                "unavailable"
            )

        else:

            reading = (
                row.extra_parameters or {}
            ).get(parameter, {})

            value = reading.get("value")

            quality = reading.get(
                "quality",
                "unavailable"
            )

        if row.status != "online":

            if quality == "good":

                quality = "stale"

            value = None

        elif quality != "good":

            value = None

        elif (
            not isinstance(value, (int, float))
            or isinstance(value, bool)
            or not math.isfinite(value)
        ):

            value = None

            quality = "invalid"

        return value, quality

    def safe_text(self, value):

        value = str(value)

        # Prevent spreadsheet formula injection.

        if value.lstrip().startswith(
            ("=", "+", "-", "@")
        ):

            return "'" + value

        return value

    async def stream_csv(
        self,
        device_id,
        parameters,
        start_time,
        end_time,
        timezone_name="Asia/Kolkata",
        include_quality=False
    ):

        local_timezone = ZoneInfo(timezone_name)

        buffer = io.StringIO(newline="")

        writer = csv.writer(buffer)

        # CSV column headings

        headers = [
            f"Timestamp ({timezone_name})",
            "Device ID",
            "Status"
        ]

        for parameter in parameters:

            label = self.get_parameter_label(
                parameter
            )

            headers.append(
                self.safe_text(label)
            )

            if include_quality:

                headers.append(
                    self.safe_text(f"{label} Quality")
                )

        writer.writerow(headers)

        # UTF-8 BOM improves Excel compatibility.

        yield "\ufeff" + buffer.getvalue()

        buffer.seek(0)
        buffer.truncate(0)

        statement = (
            select(MeterReading)
            .where(
                MeterReading.device_id == device_id,
                MeterReading.timestamp >= start_time,
                MeterReading.timestamp < end_time
            )
            .order_by(
                MeterReading.timestamp.asc(),
                MeterReading.id.asc()
            )
            .execution_options(yield_per=1000)
        )

        async with AsyncSessionLocal() as session:

            result = await session.stream_scalars(
                statement
            )

            try:

                async for batch in result.partitions(1000):

                    for row in batch:

                        timestamp = (
                            row.timestamp.astimezone(
                                local_timezone
                            ).isoformat(
                                timespec="milliseconds"
                            )
                        )

                        csv_row = [
                            timestamp,
                            str(row.device_id),
                            self.safe_text(row.status)
                        ]

                        for parameter in parameters:

                            value, quality = (
                                self.get_parameter_value(
                                    row,
                                    parameter["name"]
                                )
                            )

                            csv_row.append(
                                value
                                if value is not None
                                else ""
                            )

                            if include_quality:

                                csv_row.append(
                                    self.safe_text(quality)
                                )

                        writer.writerow(csv_row)

                    yield buffer.getvalue()

                    buffer.seek(0)
                    buffer.truncate(0)

            finally:

                await result.close()
