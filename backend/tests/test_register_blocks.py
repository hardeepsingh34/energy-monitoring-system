import asyncio
import time

from pymodbus.client import AsyncModbusTcpClient


BLOCKS = [
    ("Voltage and Current", 99, 22),
    ("Power Factor and kW", 139, 10),
    ("Frequency", 171, 2),
    ("Voltage THD", 177, 6),
    ("Current THD", 183, 6),
    ("Active Energy kWh", 199, 2),
    ("Apparent Energy kVAh", 215, 2),
]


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
        print("=" * 75)

        for name, address, count in BLOCKS:

            start = time.perf_counter()

            try:

                response = await client.read_holding_registers(
                    address=address,
                    count=count,
                    slave=1
                )

                elapsed = (
                    time.perf_counter() - start
                ) * 1000

                if response.isError():

                    print(
                        f"{name:<25} | "
                        f"Address: {address} | "
                        f"Count: {count} | FAILED"
                    )

                    print(response)

                else:

                    print(
                        f"{name:<25} | "
                        f"Address: {address} | "
                        f"Count: {count} | "
                        f"SUCCESS | {elapsed:.2f} ms"
                    )

                    print(f"Raw: {response.registers}")

            except Exception as error:

                print(f"{name}: {error}")

            await asyncio.sleep(0.2)

    finally:

        client.close()

        print("\nMeter disconnected")


if __name__ == "__main__":

    asyncio.run(main())