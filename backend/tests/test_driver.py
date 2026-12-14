import asyncio
import json
import time

from datetime import datetime, timezone

from app.drivers.driver_registry import DriverRegistry
from app.protocols.modbus_tcp import ModbusTCPReader

from tests.test_discovery import (
    check_port,
    discover_device
)


async def read_device(device, registry):

    driver = registry.match_device(device)

    if driver is None:

        return {
            "device": device,
            "status": "unsupported_device",
            "readings": None
        }

    reader = ModbusTCPReader(
        device=device,
        driver=driver
    )

    start_time = time.perf_counter()

    try:

        readings = await reader.read_all()

        return {
            "device": device,
            "driver_id": driver["driver_id"],
            "status": "online",
            "read_time_ms": round(
                (time.perf_counter() - start_time) * 1000,
                2
            ),
            "timestamp": datetime.now(
                timezone.utc
            ).isoformat(),
            "readings": readings
        }

    except Exception as error:

        return {
            "device": device,
            "driver_id": driver["driver_id"],
            "status": "error",
            "error": str(error),
            "readings": None
        }

    finally:

        reader.disconnect()


async def main():

    print("\n===== UNIVERSAL METER COMMUNICATOR =====\n")

    registry = DriverRegistry()

    print(
        f"\nTotal drivers loaded: "
        f"{len(registry.get_all_drivers())}"
    )

    endpoints = await asyncio.gather(
        *[
            check_port("127.0.0.1", port)
            for port in range(1500, 1511)
        ]
    )

    endpoints = [
        endpoint
        for endpoint in endpoints
        if endpoint is not None
    ]

    devices = await asyncio.gather(
        *[
            discover_device(endpoint)
            for endpoint in endpoints
        ]
    )

    devices = [
        device
        for device in devices
        if device is not None
    ]

    print(
        f"\nDiscovered devices: {len(devices)}"
    )

    start_time = time.perf_counter()

    results = await asyncio.gather(
        *[
            read_device(device, registry)
            for device in devices
        ]
    )

    cycle_time = (
        time.perf_counter() - start_time
    ) * 1000

    print("\n===== DEVICE READINGS =====\n")

    print(json.dumps(results, indent=4))

    print("\n===== COMMUNICATION SUMMARY =====")

    print(f"Total devices: {len(devices)}")

    print(
        f"Online devices: "
        f"{sum(r['status'] == 'online' for r in results)}"
    )

    print(
        f"Unsupported devices: "
        f"{sum(r['status'] == 'unsupported_device' for r in results)}"
    )

    print(
        f"Failed devices: "
        f"{sum(r['status'] == 'error' for r in results)}"
    )

    print(f"Read cycle: {cycle_time:.2f} ms")


if __name__ == "__main__":

    asyncio.run(main())