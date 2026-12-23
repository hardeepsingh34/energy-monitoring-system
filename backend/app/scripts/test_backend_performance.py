import asyncio
import time
import statistics
import math

from collections import Counter

from app.drivers.driver_registry import DriverRegistry
from app.services.connection_manager import ConnectionManager
from app.services.device_manager import DeviceManager
from app.services.data_collector import DataCollector


EXPECTED_METERS = 100
EXPECTED_PARAMETERS = 28

MAX_CONCURRENT = 25
TOTAL_CYCLES = 60
POLLING_INTERVAL = 1.0


def validate_meter(device):

    errors = []

    if device["status"] != "online":

        return [
            f"Meter status: {device['status']}"
        ]

    readings = device.get("readings") or {}

    if len(readings) != EXPECTED_PARAMETERS:

        errors.append(
            f"Expected {EXPECTED_PARAMETERS} parameters, "
            f"received {len(readings)}"
        )

    for name, reading in readings.items():

        value = reading.get("value")
        quality = reading.get("quality")

        if quality != "good":

            errors.append(
                f"{name}: quality={quality}"
            )

        elif value is None or not math.isfinite(value):

            errors.append(
                f"{name}: invalid value"
            )

    if errors:
        return errors

    required = {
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
        "total_energy",
    }

    missing = required - readings.keys()

    if missing:

        return [
            f"Missing parameters: {sorted(missing)}"
        ]

    def value(name):
        return readings[name]["value"]

    for phase in ("l1", "l2", "l3"):

        if not 220 <= value(f"voltage_{phase}") <= 250:
            errors.append(f"Invalid voltage {phase}")

        if not 0 <= value(f"current_{phase}") <= 100:
            errors.append(f"Invalid current {phase}")

    if not 49 <= value("frequency") <= 51:
        errors.append("Invalid frequency")

    if not 0 <= value("power_factor") <= 1:
        errors.append("Invalid power factor")

    p = value("active_power")
    q = value("reactive_power")
    s = value("apparent_power")

    if s <= 0:

        errors.append("Invalid apparent power")

    else:

        if not math.isclose(
            p / s,
            value("power_factor"),
            abs_tol=0.01
        ):

            errors.append("Power factor mismatch")

    if not math.isclose(
        p**2 + q**2,
        s**2,
        rel_tol=0.01,
        abs_tol=0.01
    ):

        errors.append("Power triangle mismatch")

    if value("total_energy") < 0:
        errors.append("Negative energy")

    return errors


async def main():

    registry = DriverRegistry()

    connection_manager = ConnectionManager(
        max_concurrent=MAX_CONCURRENT,
        max_retry_delay=30
    )

    device_manager = DeviceManager(
        driver_registry=registry,
        connection_manager=connection_manager
    )

    collector = DataCollector(
        connection_manager=connection_manager,
        polling_interval=POLLING_INTERVAL
    )

    cycle_times = []
    total_valid_samples = 0
    total_invalid_samples = 0
    missed_deadlines = 0

    try:

        print("\n========== DISCOVERY ==========\n")

        start = time.perf_counter()

        discovery = await device_manager.scan_virtual_devices()

        print(
            f"Discovered: "
            f"{discovery['discovered_devices']}"
        )

        print(
            f"Supported: "
            f"{discovery['supported_devices']}"
        )

        print(
            f"Registered: "
            f"{len(connection_manager.devices)}"
        )

        print(
            f"Discovery time: "
            f"{time.perf_counter() - start:.2f}s"
        )

        if len(connection_manager.devices) != EXPECTED_METERS:

            print("ERROR: Not all meters registered")
            return

        print("\n========== DUPLICATE TEST ==========\n")

        before = len(connection_manager.devices)

        await device_manager.scan_virtual_devices()

        after = len(connection_manager.devices)

        print(f"Before rescan: {before}")
        print(f"After rescan:  {after}")

        if before != after:

            raise RuntimeError(
                "Duplicate registration detected"
            )

        print("Duplicate test: PASSED")

        print("\n========== POLLING TEST ==========\n")

        for cycle in range(1, TOTAL_CYCLES + 1):

            start = time.perf_counter()

            snapshot = await collector.collect_once()

            cycle_ms = snapshot["cycle_time_ms"]

            cycle_times.append(cycle_ms)

            valid_meters = 0
            invalid_meters = 0

            for device in snapshot["devices"]:

                errors = validate_meter(device)

                if errors:

                    invalid_meters += 1

                    print(
                        f"INVALID | {device['device_id']} "
                        f"| {errors}"
                    )

                else:

                    valid_meters += 1

            total_valid_samples += valid_meters
            total_invalid_samples += invalid_meters

            elapsed = time.perf_counter() - start

            if elapsed > POLLING_INTERVAL:
                missed_deadlines += 1

            print(
                f"Cycle {cycle:03d} | "
                f"Time: {cycle_ms:.2f} ms | "
                f"Online: {snapshot['online_devices']}/100 | "
                f"Valid: {valid_meters} | "
                f"Invalid: {invalid_meters}"
            )

            if cycle < TOTAL_CYCLES:

                await asyncio.sleep(
                    max(
                        0,
                        POLLING_INTERVAL - elapsed
                    )
                )

        print("\n========== PERFORMANCE SUMMARY ==========\n")

        print(f"Total meters: {EXPECTED_METERS}")
        print(f"Total cycles: {TOTAL_CYCLES}")

        print(
            f"First cycle: "
            f"{cycle_times[0]:.2f} ms"
        )

        print(
            f"Average cycle: "
            f"{statistics.mean(cycle_times):.2f} ms"
        )

        print(
            f"Warm cycle average: "
            f"{statistics.mean(cycle_times[1:]):.2f} ms"
        )

        print(
            f"Fastest cycle: "
            f"{min(cycle_times):.2f} ms"
        )

        print(
            f"Slowest cycle: "
            f"{max(cycle_times):.2f} ms"
        )

        print(
            f"95th percentile: "
            f"{statistics.quantiles(cycle_times, n=100)[94]:.2f} ms"
        )

        print(
            f"Valid meter samples: "
            f"{total_valid_samples}"
        )

        print(
            f"Invalid meter samples: "
            f"{total_invalid_samples}"
        )

        print(
            f"Valid parameter samples: "
            f"{total_valid_samples * EXPECTED_PARAMETERS}"
        )

        print(
            f"Missed polling deadlines: "
            f"{missed_deadlines}"
        )

        snapshots = connection_manager.get_latest_data()

        print(
            f"Successful meter reads: "
            f"{sum(d['successful_reads'] for d in snapshots)}"
        )

        print(
            f"Failed meter reads: "
            f"{sum(d['failed_reads'] for d in snapshots)}"
        )

        print("\nManufacturer distribution:")

        manufacturers = Counter(
            d["device"]["manufacturer"]
            for d in snapshots
        )

        for manufacturer, count in manufacturers.items():

            print(f"{manufacturer}: {count}")

    finally:

        await connection_manager.disconnect_all()


if __name__ == "__main__":

    asyncio.run(main())