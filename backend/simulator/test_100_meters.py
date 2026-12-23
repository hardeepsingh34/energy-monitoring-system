import asyncio
import time

from pymodbus.client import AsyncModbusTcpClient


HOST = "127.0.0.1"
START_PORT = 1502
TOTAL_METERS = 100


async def test_meter(port):
    client = AsyncModbusTcpClient(
        host=HOST,
        port=port,
        timeout=2,
        retries=0,
    )

    start = time.perf_counter()

    try:
        connected = await client.connect()

        if not connected:
            print(f"Port {port} | OFFLINE")
            return False

        elapsed = (time.perf_counter() - start) * 1000

        print(f"Port {port} | ONLINE | {elapsed:.2f} ms")

        return True

    except Exception as exc:
        print(f"Port {port} | ERROR | {exc}")
        return False

    finally:
        client.close()


async def main():
    start = time.perf_counter()

    results = await asyncio.gather(
        *[
            test_meter(START_PORT + i)
            for i in range(TOTAL_METERS)
        ]
    )

    online = sum(results)
    offline = TOTAL_METERS - online

    elapsed = time.perf_counter() - start

    print("\n========== TEST SUMMARY ==========")
    print(f"Total meters : {TOTAL_METERS}")
    print(f"Online       : {online}")
    print(f"Offline      : {offline}")
    print(f"Test time    : {elapsed:.2f} seconds")
    print("==================================")


if __name__ == "__main__":
    asyncio.run(main())