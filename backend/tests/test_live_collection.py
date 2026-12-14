import asyncio

from app.drivers.driver_registry import DriverRegistry

from app.services.connection_manager import (
    ConnectionManager
)

from app.services.data_collector import (
    DataCollector
)

from tests.test_discovery import (
    check_port,
    discover_device
)


async def main():

    print(
        "\n===== CONTINUOUS METER MONITORING =====\n"
    )

    registry = DriverRegistry()

    manager = ConnectionManager(
        max_concurrent=20,
        max_retry_delay=30
    )

    collector = DataCollector(
        connection_manager=manager,
        polling_interval=1.0
    )

    try:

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

        for device in devices:

            driver = registry.match_device(device)

            if driver is None:

                print(
                    f"Unsupported device: "
                    f"{device.get('model_name')}"
                )

                continue

            manager.register_device(
                device=device,
                driver=driver
            )

        if not manager.devices:

            print("No supported devices found.")

            return

        print(
            f"\nRegistered devices: "
            f"{len(manager.devices)}"
        )

        await collector.start()

        await collector.task

    finally:

        await collector.stop()


if __name__ == "__main__":

    try:

        asyncio.run(main())

    except KeyboardInterrupt:

        print("\nMonitoring stopped.")
