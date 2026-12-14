import asyncio
import json
import time

from app.discovery.protocol_detector import (
    ProtocolDetector
)

from app.discovery.device_identifier import (
    DeviceIdentifier
)


async def check_port(ip, port):

    writer = None

    try:

        _, writer = await asyncio.wait_for(
            asyncio.open_connection(ip, port),
            timeout=0.5
        )

        return {
            "ip_address": ip,
            "port": port
        }

    except (OSError, asyncio.TimeoutError):

        return None

    finally:

        if writer is not None:

            writer.close()

            try:

                await writer.wait_closed()

            except OSError:

                pass


async def discover_device(endpoint):

    ip = endpoint["ip_address"]
    port = endpoint["port"]

    detector = ProtocolDetector()

    protocol = await detector.detect_modbus(
        ip=ip,
        port=port
    )

    if protocol is None:

        print(f"{ip}:{port} | Modbus not verified")

        return None

    print(f"{ip}:{port} | Modbus TCP verified")

    identifier = DeviceIdentifier()

    device = await identifier.identify(
        ip=ip,
        port=port,
        unit_id=protocol["unit_id"]
    )

    return device


async def main():

    start_time = time.perf_counter()

    ip = "127.0.0.1"

    # Simulation discovery range
    ports = range(1500, 1511)

    print("\n===== AUTOMATIC DEVICE DISCOVERY =====\n")

    print(f"Target IP: {ip}")
    print("Scanning ports: 1500 - 1510\n")

    scan_results = await asyncio.gather(
        *[
            check_port(ip, port)
            for port in ports
        ]
    )

    endpoints = [
        result
        for result in scan_results
        if result is not None
    ]

    print(
        f"Discovered endpoints: {len(endpoints)}\n"
    )

    results = await asyncio.gather(
        *[
            discover_device(endpoint)
            for endpoint in endpoints
        ]
    )

    devices = [
        device
        for device in results
        if device is not None
    ]

    elapsed = time.perf_counter() - start_time

    print("\n===== DISCOVERED DEVICES =====\n")

    print(
        json.dumps(
            devices,
            indent=4
        )
    )

    print("\n===== DISCOVERY SUMMARY =====")

    print(f"Endpoints found: {len(endpoints)}")
    print(f"Modbus devices: {len(devices)}")

    identified = sum(
        device["status"] == "identified"
        for device in devices
    )

    print(f"Identified devices: {identified}")
    print(f"Scan time: {elapsed:.2f} seconds")


if __name__ == "__main__":

    asyncio.run(main())