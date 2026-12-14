import asyncio
import struct

from pymodbus.client import AsyncModbusTcpClient


METER_IP = "192.168.1.122"
METER_PORT = 502
UNIT_ID = 1


REGISTERS = {
    "Voltage L1": (99, "V"),
    "Voltage L2": (101, "V"),
    "Voltage L3": (103, "V"),
    "Average Voltage": (105, "V"),
    "Current L1": (113, "A"),
    "Current L2": (115, "A"),
    "Current L3": (117, "A"),
    "Power Factor": (139, ""),
    "Active Power": (147, "kW"),
    "Reactive Power": (155, "kVAr"),
    "Apparent Power": (163, "kVA"),
    "Frequency": (171, "Hz"),
}


def decode_float(registers, word_order="big"):

    words = list(registers)

    if word_order == "little":
        words.reverse()

    raw = struct.pack(">HH", *words)

    return struct.unpack(">f", raw)[0]


async def main():

    client = AsyncModbusTcpClient(
        host=METER_IP,
        port=METER_PORT,
        timeout=3,
        retries=0
    )

    try:

        connected = await client.connect()

        if not connected:
            print("Connection failed!")
            return

        print("\nElite 440 connected successfully!")
        print("=" * 75)

        for name, (address, unit) in REGISTERS.items():

            try:

                response = await client.read_holding_registers(
                    address=address,
                    count=2,
                    slave=UNIT_ID
                )

                if response.isError():

                    print(
                        f"{name:<20} | "
                        f"Address: {address} | "
                        f"Error: {response}"
                    )

                    continue

                registers = response.registers

                big = decode_float(registers, "big")
                little = decode_float(registers, "little")

                print(
                    f"{name:<20} | "
                    f"Raw: {str(registers):<16} | "
                    f"Big: {big:.4f} {unit} | "
                    f"Little: {little:.4f} {unit}"
                )

            except Exception as error:

                print(f"{name}: {error}")

            await asyncio.sleep(0.2)

    finally:

        client.close()

        print("\nMeter disconnected.")


if __name__ == "__main__":

    asyncio.run(main())