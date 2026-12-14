import asyncio
import json
import time

from app.drivers.driver_registry import DriverRegistry
from app.protocols.modbus_tcp import ModbusTCPReader


async def main():

    registry = DriverRegistry()

    device = {
        "ip_address": "192.168.1.122",
        "port": 502,
        "unit_id": 1,
        "protocol": "Modbus TCP",
        "manufacturer": "Secure Meters",
        "model_name": "Elite 440",
        "status": "manually_identified"
    }

    driver = registry.match_device(device)

    if not driver:
        print("Secure Elite 440 driver not found!")
        return

    print("\nDriver matched successfully!")
    print(f"Driver ID: {driver['driver_id']}")

    reader = ModbusTCPReader(device, driver)

    try:

        for cycle in range(1, 6):

            start_time = time.perf_counter()

            readings = await reader.read_all()

            elapsed = (
                time.perf_counter() - start_time
            ) * 1000

            print("\n" + "=" * 65)

            print(f"Cycle: {cycle}")
            print(f"Read time: {elapsed:.2f} ms")

            print(
                json.dumps(
                    readings,
                    indent=4,
                    default=str
                )
            )

            await asyncio.sleep(1)

    except Exception as error:

        print(f"Reading failed: {error}")

    finally:

        reader.disconnect()

        print("\nMeter disconnected.")


if __name__ == "__main__":

    asyncio.run(main())