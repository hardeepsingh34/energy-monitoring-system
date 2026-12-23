import asyncio
import time
import statistics

from pymodbus.client import AsyncModbusTcpClient


HOST = "127.0.0.1"
START_PORT = 1502
TOTAL_METERS = 100

UNIT_ID = 1
REGISTER_ADDRESS = 0
REGISTER_COUNT = 10

MAX_CONCURRENT_CONNECTIONS = 25
TIMEOUT = 3
POLLING_INTERVAL = 1
TOTAL_CYCLES = 10


async def read_meter(port, semaphore):

    async with semaphore:

        client = AsyncModbusTcpClient(
            host=HOST,
            port=port,
            timeout=TIMEOUT,
            retries=0,
        )

        start = time.perf_counter()

        try:
            connected = await client.connect()

            if not connected:
                raise ConnectionError("Connection failed")

            response = await client.read_holding_registers(
                address=REGISTER_ADDRESS,
                count=REGISTER_COUNT,
                slave=UNIT_ID,
            )

            if response.isError():
                raise RuntimeError(str(response))

            elapsed = (
                time.perf_counter() - start
            ) * 1000

            return {
                "port": port,
                "success": True,
                "registers": response.registers,
                "response_ms": elapsed,
            }

        except Exception as exc:

            return {
                "port": port,
                "success": False,
                "error": str(exc),
            }

        finally:
            client.close()


async def polling_cycle(cycle, semaphore):

    start = time.perf_counter()

    results = await asyncio.gather(
        *[
            read_meter(START_PORT + i, semaphore)
            for i in range(TOTAL_METERS)
        ]
    )

    cycle_ms = (
        time.perf_counter() - start
    ) * 1000

    successful = [
        result for result in results
        if result["success"]
    ]

    failed = [
        result for result in results
        if not result["success"]
    ]

    response_times = [
        result["response_ms"]
        for result in successful
    ]

    print(f"\n{'=' * 55}")
    print(f"POLLING CYCLE {cycle}")
    print(f"{'=' * 55}")

    print(f"Total meters      : {TOTAL_METERS}")
    print(f"Successful        : {len(successful)}")
    print(f"Failed            : {len(failed)}")
    print(f"Total cycle time  : {cycle_ms:.2f} ms")

    if response_times:

        print(
            f"Average response  : "
            f"{statistics.mean(response_times):.2f} ms"
        )

        print(
            f"Fastest response  : "
            f"{min(response_times):.2f} ms"
        )

        print(
            f"Slowest response  : "
            f"{max(response_times):.2f} ms"
        )

    print("\nSample register readings:")

    for result in successful[:3]:
        print(
            f"Meter {result['port']} | "
            f"{result['registers']}"
        )

    for result in failed:
        print(
            f"FAILED {result['port']} | "
            f"{result['error']}"
        )

    return cycle_ms


async def main():

    semaphore = asyncio.Semaphore(
        MAX_CONCURRENT_CONNECTIONS
    )

    cycle_times = []

    for cycle in range(1, TOTAL_CYCLES + 1):

        cycle_ms = await polling_cycle(
            cycle,
            semaphore,
        )

        cycle_times.append(cycle_ms)

        if cycle < TOTAL_CYCLES:
            await asyncio.sleep(
                max(
                    0,
                    POLLING_INTERVAL - cycle_ms / 1000
                )
            )

    print("\n========== FINAL PERFORMANCE ==========")

    print(f"Total cycles : {TOTAL_CYCLES}")

    print(
        f"Average cycle: "
        f"{statistics.mean(cycle_times):.2f} ms"
    )

    print(
        f"Fastest cycle: "
        f"{min(cycle_times):.2f} ms"
    )

    print(
        f"Slowest cycle: "
        f"{max(cycle_times):.2f} ms"
    )


if __name__ == "__main__":
    asyncio.run(main())