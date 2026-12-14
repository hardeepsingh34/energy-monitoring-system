import asyncio
import time

from datetime import datetime, timezone
from app.protocols.modbus_tcp import ModbusTCPReader


class ManagedDevice:

    def __init__(self, device, driver):

        self.device = device
        self.driver = driver

        self.device_id = (
            f"{device['ip_address']}:"
            f"{device.get('port', 502)}:"
            f"{device.get('unit_id', 1)}"
        )

        self.reader = ModbusTCPReader(
            device=device,
            driver=driver
        )

        self.lock = asyncio.Lock()

        self.status = "disconnected"

        self.latest_readings = None
        self.last_success = None
        self.last_attempt = None
        self.last_error = None

        self.read_time_ms = None

        self.successful_reads = 0
        self.failed_reads = 0
        self.consecutive_failures = 0

        self.next_retry = 0.0

    def get_snapshot(self):

        return {
            "device_id": self.device_id,
            "device": self.device,
            "driver_id": self.driver["driver_id"],
            "status": self.status,
            "read_time_ms": self.read_time_ms,
            "last_success": self.last_success,
            "last_attempt": self.last_attempt,
            "last_error": self.last_error,
            "successful_reads": self.successful_reads,
            "failed_reads": self.failed_reads,
            "consecutive_failures": self.consecutive_failures,
            "readings": self.latest_readings
        }


class ConnectionManager:

    def __init__(
        self,
        max_concurrent=20,
        max_retry_delay=30
    ):

        self.devices = {}

        self.semaphore = asyncio.Semaphore(
            max_concurrent
        )

        self.max_retry_delay = max_retry_delay

    def register_device(self, device, driver):

        device_id = (
            f"{device['ip_address']}:"
            f"{device.get('port', 502)}:"
            f"{device.get('unit_id', 1)}"
        )

        if device_id in self.devices:

            return device_id

        managed_device = ManagedDevice(
            device=device,
            driver=driver
        )

        self.devices[device_id] = managed_device

        print(
            f"Device registered: {device_id} | "
            f"{device.get('model_name')}"
        )

        return device_id

    @staticmethod
    def utc_now():

        return datetime.now(
            timezone.utc
        ).isoformat()

    @staticmethod
    def mark_stale(readings):

        if readings is None:

            return None

        return {
            name: {
                **parameter,
                "quality": (
                    "invalid"
                    if parameter.get("quality") == "invalid"
                    else "stale"
                )
            }
            for name, parameter in readings.items()
        }

    async def read_device(self, device_id):

        managed = self.devices[device_id]

        async with managed.lock:

            if time.monotonic() < managed.next_retry:

                return managed.get_snapshot()

            async with self.semaphore:

                managed.last_attempt = self.utc_now()

                start_time = time.perf_counter()

                try:

                    readings = (
                        await managed.reader.read_all()
                    )

                    managed.latest_readings = readings

                    managed.status = "online"

                    managed.last_success = self.utc_now()

                    managed.last_error = None

                    managed.successful_reads += 1

                    managed.consecutive_failures = 0

                    managed.next_retry = 0.0

                except asyncio.CancelledError:

                    managed.reader.disconnect()

                    managed.status = "disconnected"

                    managed.latest_readings = (
                        self.mark_stale(
                            managed.latest_readings
                        )
                    )

                    raise

                except Exception as error:

                    managed.reader.disconnect()

                    managed.status = "offline"

                    managed.failed_reads += 1

                    managed.consecutive_failures += 1

                    managed.last_error = str(error)

                    managed.latest_readings = (
                        self.mark_stale(
                            managed.latest_readings
                        )
                    )

                    retry_delay = min(
                        2 ** min(
                            managed.consecutive_failures - 1,
                            10
                        ),
                        self.max_retry_delay
                    )

                    managed.next_retry = (
                        time.monotonic() + retry_delay
                    )

                    print(
                        f"Communication failed: "
                        f"{device_id} | {error} | "
                        f"Retry in {retry_delay}s"
                    )

                finally:

                    managed.read_time_ms = round(
                        (
                            time.perf_counter()
                            - start_time
                        ) * 1000,
                        2
                    )

                return managed.get_snapshot()

    async def read_all(self):

        device_ids = list(self.devices.keys())

        return await asyncio.gather(
            *[
                self.read_device(device_id)
                for device_id in device_ids
            ]
        )

    def get_latest_data(self):

        return [
            managed.get_snapshot()
            for managed in self.devices.values()
        ]

    async def remove_device(self, device_id):

        managed = self.devices.get(device_id)

        if managed is None:

            return False

        async with managed.lock:

            managed.reader.disconnect()

            self.devices.pop(device_id, None)

        return True

    async def disconnect_all(self):

        for managed in self.devices.values():

            async with managed.lock:

                managed.reader.disconnect()

                managed.status = "disconnected"

                managed.latest_readings = (
                    self.mark_stale(
                        managed.latest_readings
                    )
                )

        print("All meter connections closed.")