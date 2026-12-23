import asyncio
import time
import json

from collections import Counter

from app.discovery.network_scanner import NetworkScanner
from app.discovery.protocol_detector import ProtocolDetector
from app.discovery.device_identifier import DeviceIdentifier
from app.drivers.driver_registry import DriverRegistry


START_PORT = 1502
END_PORT = 1601
MAX_CONCURRENCY = 25
UNIT_ID = 1


async def inspect_device(
    endpoint,
    detector,
    identifier,
    registry,
    semaphore,
):
    async with semaphore:

        ip = endpoint["ip_address"]
        port = endpoint["port"]

        start = time.perf_counter()

        result = {
            **endpoint,
            "unit_id": UNIT_ID,
            "driver_id": None,
            "manufacturer": "Unknown",
            "model_name": "Unknown",
        }

        try:

            protocol = await detector.detect_modbus(
                ip=ip,
                port=port,
                unit_id=UNIT_ID,
            )

            if not protocol:
                result["status"] = "unverified"
                return result

            result.update(protocol)

            device = await identifier.identify(
                ip=ip,
                port=port,
                unit_id=UNIT_ID,
            )

            result.update(device)

            if device["status"] != "identified":
                return result

            driver = registry.match_device(device)

            if driver is None:
                result["status"] = "driver_not_found"
                return result

            result["driver_id"] = driver["driver_id"]
            result["status"] = "ready"

            result["suggested_name"] = (
                f"EM-{port - START_PORT + 1:03d}"
            )

            return result

        except Exception as error:

            result["status"] = "error"
            result["error"] = str(error)

            return result

        finally:

            result["discovery_ms"] = round(
                (time.perf_counter() - start) * 1000,
                2,
            )


async def main():

    start = time.perf_counter()

    scanner = NetworkScanner(
        timeout=1,
        concurrency=MAX_CONCURRENCY,
    )

    detector = ProtocolDetector(timeout=2)
    identifier = DeviceIdentifier(timeout=2)
    registry = DriverRegistry()

    semaphore = asyncio.Semaphore(
        MAX_CONCURRENCY
    )

    print("\n========== NETWORK SCAN ==========\n")

    scan = await scanner.scan_virtual_meters(
        start_port=START_PORT,
        end_port=END_PORT,
    )

    print(f"Scanned ports: {scan['scanned_ports']}")
    print(f"Reachable: {scan['discovered_devices']}")
    print(f"Scan time: {scan['scan_time_seconds']} s")

    print("\n========== IDENTIFICATION ==========\n")

    results = await asyncio.gather(
        *[
            inspect_device(
                endpoint,
                detector,
                identifier,
                registry,
                semaphore,
            )
            for endpoint in scan["devices"]
        ]
    )

    for device in results:

        print(
            f"Port {device['port']} | "
            f"{device['manufacturer']} | "
            f"{device['model_name']} | "
            f"Driver: {device['driver_id']} | "
            f"Status: {device['status']} | "
            f"{device['discovery_ms']} ms"
        )

    statuses = Counter(
        device["status"]
        for device in results
    )

    manufacturers = Counter(
        device["manufacturer"]
        for device in results
    )

    print("\n========== DISCOVERY SUMMARY ==========")

    print(f"Expected meters : {END_PORT - START_PORT + 1}")
    print(f"Reachable       : {len(results)}")
    print(f"Ready           : {statuses['ready']}")
    print(f"Unverified      : {statuses['unverified']}")
    print(f"Unidentified    : {statuses['unidentified']}")
    print(f"Missing drivers : {statuses['driver_not_found']}")
    print(f"Errors          : {statuses['error']}")
    print(f"Offline         : {statuses['offline']}")

    print("\nManufacturer distribution:")

    for manufacturer, count in manufacturers.items():
        print(f"{manufacturer}: {count}")

    print(
        f"\nTotal discovery time: "
        f"{time.perf_counter() - start:.2f} seconds"
    )

    with open(
        "discovery_results.json",
        "w",
        encoding="utf-8",
    ) as file:

        json.dump(
            results,
            file,
            indent=4,
        )

    print("\nResults saved to discovery_results.json")


if __name__ == "__main__":
    asyncio.run(main())