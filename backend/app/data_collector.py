import asyncio
import time

from datetime import datetime, timezone


class DataCollector:

    def __init__(
        self,
        connection_manager,
        polling_interval=1.0
    ):

        if polling_interval <= 0:
            raise ValueError(
                "Polling interval must be positive"
            )

        self.connection_manager = connection_manager
        self.polling_interval = polling_interval

        self.running = False
        self.task = None

        self.cycle_count = 0
        self.cycle_time_ms = 0.0

        self.latest_snapshot = None

    async def collect_once(self):

        start_time = time.perf_counter()

        devices = await self.connection_manager.read_all()

        self.cycle_count += 1

        self.cycle_time_ms = round(
            (time.perf_counter() - start_time) * 1000,
            2
        )

        online_count = sum(
            device["status"] == "online"
            for device in devices
        )

        self.latest_snapshot = {
            "timestamp": datetime.now(
                timezone.utc
            ).isoformat(),

            "cycle_count": self.cycle_count,

            "cycle_time_ms": self.cycle_time_ms,

            "total_devices": len(devices),

            "online_devices": online_count,

            "offline_devices": len(devices) - online_count,

            "devices": devices
        }

        return self.latest_snapshot

    async def collection_loop(self):

        try:

            while self.running:

                start_time = time.perf_counter()

                snapshot = await self.collect_once()

                self.print_summary(snapshot)

                elapsed = (
                    time.perf_counter() - start_time
                )

                sleep_time = max(
                    0,
                    self.polling_interval - elapsed
                )

                await asyncio.sleep(sleep_time)

        finally:

            self.running = False

    def print_summary(self, snapshot):

        print(
            f"\nCycle: {snapshot['cycle_count']} | "
            f"Time: {snapshot['cycle_time_ms']} ms | "
            f"Online: {snapshot['online_devices']}/"
            f"{snapshot['total_devices']}"
        )

        for device in snapshot["devices"]:

            model = device["device"].get(
                "model_name", "Unknown"
            )

            readings = device["readings"]

            if (
                device["status"] != "online"
                or readings is None
            ):

                print(
                    f"{model} | "
                    f"Status: {device['status'].upper()} | "
                    f"Last success: {device['last_success']}"
                )

                continue

            voltage = readings.get(
                "voltage_l1", {}
            ).get("value")

            current = readings.get(
                "current_l1", {}
            ).get("value")

            power = readings.get(
                "active_power", {}
            ).get("value")

            energy = readings.get(
                "total_energy", {}
            ).get("value")

            print(
                f"{model} | "
                f"Voltage: {voltage} V | "
                f"Current: {current} A | "
                f"Power: {power} kW | "
                f"Energy: {energy} kWh | "
                f"Read: {device['read_time_ms']} ms"
            )

    async def start(self):

        if self.task and not self.task.done():
            return

        self.running = True

        self.task = asyncio.create_task(
            self.collection_loop()
        )

        print("Continuous data collector started.")

    async def stop(self):

        self.running = False

        if self.task:

            self.task.cancel()

            await asyncio.gather(
                self.task,
                return_exceptions=True
            )

            self.task = None

        await self.connection_manager.disconnect_all()

        print("Continuous data collector stopped.")

    def get_latest_snapshot(self):

        return self.latest_snapshot