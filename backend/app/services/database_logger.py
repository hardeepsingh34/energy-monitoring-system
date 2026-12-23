
import asyncio
import math
import logging

from datetime import datetime
from sqlalchemy.dialects.postgresql import insert

from app.database import AsyncSessionLocal
from app.models.device import Device
from app.models.meter_reading import MeterReading
import time

from ipaddress import ip_address

logger = logging.getLogger(__name__)


class DatabaseLogger:

    PARAMETERS = (
        "voltage_l1",
        "voltage_l2",
        "voltage_l3",
        "current_l1",
        "current_l2",
        "current_l3",
        "frequency",
        "power_factor",
        "active_power",
        "reactive_power",
        "apparent_power",
        "total_energy"
    )

    def __init__(
        self,
        data_collector,
        logging_interval=5
    ):

        if logging_interval <= 0:
            raise ValueError(
                "Logging interval must be positive"
            )


        self.last_write_time_ms = 0.0
        self.average_write_time_ms = 0.0
        self.max_write_time_ms = 0.0
        self.successful_writes = 0
        self.total_write_time_ms = 0.0

        self.write_lock = asyncio.Lock()
        self.data_collector = data_collector
        self.logging_interval = logging_interval

        self.running = False
        self.task = None

        self.total_saved = 0
        self.failed_writes = 0

        self.last_saved_cycle = None
        self.last_saved_at = None
        self.last_error = None

    async def register_device(
        self,
        session,
        snapshot
    ):

        device = snapshot["device"]

        statement = insert(Device).values(
            device_name=device.get(
                "device_name",
                device.get("model_name", "Unknown Meter")
            ),
            manufacturer=device.get(
                "manufacturer", "Unknown"
            ),
            model=device.get(
                "model_name", "Unknown"
            ),
            ip_address=device["ip_address"],
            port=device.get("port", 502),
            unit_id=device.get("unit_id", 1),
            protocol=device.get(
                "protocol", "Modbus TCP"
            ),
            driver_id=snapshot["driver_id"],
            enabled=True
        )

        statement = statement.on_conflict_do_update(
            constraint="uq_device_endpoint",
            set_={
                "manufacturer":
                    statement.excluded.manufacturer,
                "model":
                    statement.excluded.model,
                "driver_id":
                    statement.excluded.driver_id
            }
        ).returning(Device.device_id)

        result = await session.execute(statement)

        return result.scalar_one()

    def validate_reading(self, reading, status):

        reading = reading or {}

        value = reading.get("value")
        unit = reading.get("unit", "")
        quality = reading.get(
            "quality", "unavailable"
        )

        if status != "online":

            value = None

            if quality == "good":
                quality = "stale"

        elif quality != "good":

            value = None

        elif (
            not isinstance(value, (int, float))
            or isinstance(value, bool)
            or not math.isfinite(value)
        ):

            value = None
            quality = "invalid"

        return {
            "value": value,
            "unit": unit,
            "quality": quality
        }

    def prepare_reading(
        self,
        device_id,
        snapshot,
        timestamp
    ):

        readings = snapshot.get("readings") or {}
        status = snapshot.get("status", "unknown")

        row = {
            "device_id": device_id,
            "timestamp": timestamp,
            "status": status,
            "quality": {},
            "extra_parameters": {}
        }

        # Store standard parameters in fixed columns.

        for parameter in self.PARAMETERS:

            reading = self.validate_reading(
                readings.get(parameter),
                status
            )

            row[parameter] = reading["value"]

            row["quality"][parameter] = (
                reading["quality"]
            )

        # Automatically store additional parameters.

        for parameter, reading in readings.items():

            if parameter in self.PARAMETERS:
                continue

            validated = self.validate_reading(
                reading,
                status
            )

            row["extra_parameters"][parameter] = {
                "value": validated["value"],
                "unit": validated["unit"],
                "quality": validated["quality"]
            }

        return row

    async def save_snapshot(self):

        async with self.write_lock:

            started_at = time.perf_counter()

            snapshot = (
                self.data_collector.get_latest_snapshot()
            )

            if not snapshot:
                return 0

            cycle = snapshot["cycle_count"]

            if cycle == self.last_saved_cycle:
                return 0

            devices = snapshot.get("devices", [])

            if not devices:
                return 0

            timestamp = datetime.fromisoformat(
                snapshot["timestamp"]
            )

            rows = []

            async with AsyncSessionLocal() as session:

                async with session.begin():

                    registered_devices = (
                        await self.register_devices_bulk(
                            session,
                            devices
                        )
                    )

                    for device_snapshot in devices:

                        endpoint = self.get_endpoint(
                            device_snapshot["device"]
                        )

                        device_id = registered_devices.get(
                            endpoint
                        )

                        if device_id is None:
                            continue

                        row = self.prepare_reading(
                            device_id,
                            device_snapshot,
                            timestamp
                        )

                        rows.append(row)

                    if rows:

                        await session.execute(
                            insert(MeterReading),
                            rows
                        )

            # Transaction committed successfully.

            elapsed_ms = (
                time.perf_counter() - started_at
            ) * 1000

            self.last_write_time_ms = round(
                elapsed_ms, 2
            )

            self.successful_writes += 1

            self.total_write_time_ms += elapsed_ms

            self.average_write_time_ms = round(
                self.total_write_time_ms
                / self.successful_writes,
                2
            )

            self.max_write_time_ms = max(
                self.max_write_time_ms,
                self.last_write_time_ms
            )

            self.last_saved_cycle = cycle

            self.last_saved_at = timestamp.isoformat()

            self.total_saved += len(rows)

            self.last_error = None

            print(
                f"Database | "
                f"Saved: {len(rows)} | "
                f"Total: {self.total_saved} | "
                f"Write: {self.last_write_time_ms} ms | "
                f"Avg: {self.average_write_time_ms} ms | "
                f"Max: {self.max_write_time_ms} ms"
            )

            return len(rows)
        
    async def logging_loop(self):

        loop = asyncio.get_running_loop()

        try:

            while self.running:

                started_at = loop.time()

                try:

                    await self.save_snapshot()

                except asyncio.CancelledError:

                    raise

                except Exception as error:

                    self.failed_writes += 1
                    self.last_error = str(error)

                    logger.exception(
                        "Database logging failed"
                    )

                elapsed = loop.time() - started_at

                await asyncio.sleep(
                    max(
                        0,
                        self.logging_interval - elapsed
                    )
                )

        finally:

            self.running = False

    async def start(self):

        if self.running:
            return

        self.running = True

        self.task = asyncio.create_task(
            self.logging_loop()
        )

        print(
            "Database logger started"
            f" | Interval: {self.logging_interval}s"
        )

    async def stop(self):

        self.running = False

        if self.task:

            self.task.cancel()

            await asyncio.gather(
                self.task,
                return_exceptions=True
            )

            self.task = None

        print("Database logger stopped")

    def get_status(self):

        return {
            "running": self.running,

            "logging_interval":
                self.logging_interval,

            "total_saved":
                self.total_saved,

            "successful_writes":
                self.successful_writes,

            "failed_writes":
                self.failed_writes,

            "last_saved_at":
                self.last_saved_at,

            "last_error":
                self.last_error,

            "last_write_time_ms":
                self.last_write_time_ms,

            "average_write_time_ms":
                self.average_write_time_ms,

            "max_write_time_ms":
                self.max_write_time_ms
        }
    @staticmethod
    def get_endpoint(device):

        return (
            str(ip_address(str(device["ip_address"]))),
            int(device.get("port", 502)),
            int(device.get("unit_id", 1))
        )


    async def register_devices_bulk(
        self,
        session,
        snapshots
    ):

        devices = {}

        for snapshot in snapshots:

            device = snapshot["device"]

            endpoint = self.get_endpoint(device)

            devices[endpoint] = {
                "device_name": device.get(
                    "device_name",
                    device.get(
                        "model_name",
                        "Unknown Meter"
                    )
                ),
                "manufacturer": device.get(
                    "manufacturer",
                    "Unknown"
                ),
                "model": device.get(
                    "model_name",
                    "Unknown"
                ),
                "ip_address": endpoint[0],
                "port": endpoint[1],
                "unit_id": endpoint[2],
                "protocol": device.get(
                    "protocol",
                    "Modbus TCP"
                ),
                "driver_id": snapshot["driver_id"],
                "enabled": True
            }

        if not devices:
            return {}

        statement = insert(Device).values(
            list(devices.values())
        )

        statement = statement.on_conflict_do_update(
            constraint="uq_device_endpoint",
            set_={
                "manufacturer":
                    statement.excluded.manufacturer,

                "model":
                    statement.excluded.model,

                "driver_id":
                    statement.excluded.driver_id
            }
        ).returning(
            Device.device_id,
            Device.ip_address,
            Device.port,
            Device.unit_id,
            Device.enabled
        )

        result = await session.execute(statement)

        registered_devices = {}

        for row in result:

            endpoint = (
                str(ip_address(str(row.ip_address))),
                row.port,
                row.unit_id
            )

            if row.enabled:
                registered_devices[endpoint] = row.device_id

        return registered_devices
