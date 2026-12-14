import asyncio
import struct

from pymodbus.client import AsyncModbusTcpClient


REGISTERS = {
    "voltage_l12": 107,
    "voltage_l23": 109,
    "voltage_l31": 111,
    "current_neutral": 119,
    "power_factor_l1": 133,
    "power_factor_l2": 135,
    "power_factor_l3": 137,
    "meter_temperature": 175,
    "voltage_thd_l1": 177,
    "voltage_thd_l2": 179,
    "voltage_thd_l3": 181,
    "import_energy": 199,
    "export_energy": 201
}


async def main():

    client = AsyncModbusTcpClient(
        host="192.168.1.122",
        port=502,
        timeout=3,
        retries=0
    )

    try:

        if not await client.connect():
            print("Connection failed")
            return

        print("Elite 440-445 connected")
        print("=" * 70)

        for name, address in REGISTERS.items():

            try:

                response = await client.read_holding_registers(
                    address=address,
                    count=2,
                    slave=1
                )

                if response.isError():
                    print(f"{name}: {response}")
                    continue

                raw = response.registers

                value = struct.unpack(
                    ">f",
                    struct.pack(">HH", raw[1], raw[0])
                )[0]

                print(
                    f"{name:<25} | "
                    f"Address: {address} | "
                    f"Raw: {raw} | "
                    f"Value: {value:.6f}"
                )

            except Exception as error:
                print(f"{name}: {error}")

            await asyncio.sleep(0.2)

    finally:
        client.close()


if __name__ == "__main__":
    asyncio.run(main())