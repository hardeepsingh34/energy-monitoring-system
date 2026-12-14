
from datetime import datetime
from uuid import UUID

from sqlalchemy import select

from app.database import AsyncSessionLocal
from app.models.device import Device
from app.models.meter_reading import MeterReading


class HistoryService:

    PARAMETERS = {
        "voltage_l1": "V",
        "voltage_l2": "V",
        "voltage_l3": "V",
        "current_l1": "A",
        "current_l2": "A",
        "current_l3": "A",
        "frequency": "Hz",
        "power_factor": "PF",
        "active_power": "kW",
        "reactive_power": "kVAr",
        "apparent_power": "kVA",
        "total_energy": "kWh"
    }

    async def get_devices(self):

        async with AsyncSessionLocal() as session:

            statement = select(Device).order_by(
                Device.device_name
            )

            result = await session.execute(statement)

            devices = result.scalars().all()

            return [
                {
                    "device_id": str(device.device_id),
                    "device_name": device.device_name,
                    "manufacturer": device.manufacturer,
                    "model": device.model,
                    "ip_address": str(device.ip_address),
                    "port": device.port,
                    "unit_id": device.unit_id,
                    "driver_id": device.driver_id,
                    "enabled": device.enabled
                }
                for device in devices
            ]

    def serialize_reading(self, row):

        readings = {}

        quality = row.quality or {}

        for parameter, unit in self.PARAMETERS.items():

            readings[parameter] = {
                "value": getattr(row, parameter),
                "unit": unit,
                "quality": quality.get(
                    parameter, "unavailable"
                )
            }

        readings.update(
            row.extra_parameters or {}
        )

        return {
            "id": row.id,
            "device_id": str(row.device_id),
            "timestamp": row.timestamp.isoformat(),
            "status": row.status,
            "readings": readings
        }

    async def get_readings(
        self,
        device_id: UUID,
        start_time: datetime,
        end_time: datetime,
        limit: int = 500,
        before_id: int | None = None
    ):

        async with AsyncSessionLocal() as session:

            statement = select(MeterReading).where(
                MeterReading.device_id == device_id,
                MeterReading.timestamp >= start_time,
                MeterReading.timestamp < end_time
            )

            if before_id is not None:

                statement = statement.where(
                    MeterReading.id < before_id
                )

            statement = statement.order_by(
                MeterReading.id.desc()
            ).limit(limit + 1)

            result = await session.execute(statement)

            rows = result.scalars().all()

            has_more = len(rows) > limit

            rows = rows[:limit]

            return {
                "device_id": str(device_id),
                "start_time": start_time.isoformat(),
                "end_time": end_time.isoformat(),
                "returned_records": len(rows),
                "has_more": has_more,
                "next_before_id": (
                    rows[-1].id
                    if has_more and rows
                    else None
                ),
                "readings": [
                    self.serialize_reading(row)
                    for row in rows
                ]
            }

    async def get_parameters(
        self,
        device_id: UUID
    ):

        async with AsyncSessionLocal() as session:

            statement = (
                select(MeterReading)
                .where(
                    MeterReading.device_id == device_id,
                    MeterReading.status == "online"
                )
                .order_by(
                    MeterReading.timestamp.desc(),
                    MeterReading.id.desc()
                )
                .limit(1)
            )

            result = await session.execute(statement)

            row = result.scalar_one_or_none()

            if row is None:
                return []

            parameters = []

            for name, unit in self.PARAMETERS.items():

                quality = (row.quality or {}).get(name)

                if quality in (
                    None, "unavailable"
                ):
                    continue

                parameters.append({
                    "name": name,
                    "unit": unit,
                    "storage": "column"
                })

            for name, reading in (
                row.extra_parameters or {}
            ).items():

                parameters.append({
                    "name": name,
                    "unit": reading.get("unit", ""),
                    "storage": "jsonb"
                })

            return parameters
