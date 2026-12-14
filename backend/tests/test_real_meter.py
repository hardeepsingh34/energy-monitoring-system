import asyncio
import json

from app.discovery.protocol_detector import ProtocolDetector
from app.discovery.device_identifier import DeviceIdentifier


METER_IP = "192.168.1.122"
METER_PORT = 502
UNIT_ID = 1


async def main():

    print("\nTesting Secure Elite 440...")
    print(f"IP Address: {METER_IP}")
    print(f"Port: {METER_PORT}")
    print(f"Unit ID: {UNIT_ID}")

    detector = ProtocolDetector(timeout=3)

    print("\nDetecting communication protocol...")

    protocol = await detector.detect_modbus(
        ip=METER_IP,
        port=METER_PORT,
        unit_id=UNIT_ID
    )

    print(json.dumps(protocol, indent=4, default=str))

    if not protocol:

        print("\nModbus protocol could not be verified.")

        return

    identifier = DeviceIdentifier(timeout=3)

    print("\nReading device identification...")

    device = await identifier.identify(
        ip=METER_IP,
        port=METER_PORT,
        unit_id=UNIT_ID
    )

    print("\nDevice identification result:")

    print(json.dumps(device, indent=4, default=str))


if __name__ == "__main__":

    asyncio.run(main())