import asyncio
import struct
import time
import math

from collections import Counter
from pymodbus.client import AsyncModbusTcpClient


HOST = "127.0.0.1"
START_PORT = 1502
TOTAL_METERS = 100
MAX_CONCURRENCY = 25
UNIT_ID = 1

KEYS = [
    "voltage_l1",
    "voltage_l2",
    "voltage_l3",
    "current_l1",
    "current_l2",
    "current_l3",
    "frequency",
    "power_factor",
    "active_power",
    "reactive_power",
    "apparent_power",
    "total_energy",
    "voltage_l12",
    "voltage_l23",
    "voltage_l31",
    "voltage_avg",
    "voltage_ll_avg",
    "current_neutral",
    "current_avg",
    "voltage_thd_l1",
    "voltage_thd_l2",
    "voltage_thd_l3",
    "voltage_thd_avg",
    "current_thd_l1",
    "current_thd_l2",
    "current_thd_l3",
    "current_thd_avg",
    "apparent_energy",
]

CONFIGS = {
    "SIM-PM5560": {
        "manufacturer": "Schneider",
        "offset": 0,
        "word_order": "big",
    },
    "SIM-PAC3200": {
        "manufacturer": "Siemens",
        "offset": 100,
        "word_order": "little",
    },
    "SIM-M4M20": {
        "manufacturer": "ABB",
        "offset": 200,
        "word_order": "big",
    },
}


def decode_float(registers, word_order):

    words = list(registers)

    if word_order == "little":
        words.reverse()

    packed = struct.pack(">HH", *words)

    return struct.unpack(">f", packed)[0]


def validate_readings(data):

    errors = []

    for key, value in data.items():

        if not math.isfinite(value):
            errors.append(f"{key}: Invalid value")

    for phase in ["l1", "l2", "l3"]:

        voltage = data[f"voltage_{phase}"]

        if not 220 <= voltage <= 250:
            errors.append(
                f"Voltage {phase}: {voltage}"
            )

        current = data[f"current_{phase}"]

        if not 0 <= current <= 100:
            errors.append(
                f"Current {phase}: {current}"
            )

    if not 49 <= data["frequency"] <= 51:
        errors.append("Invalid frequency")

    if not 0 <= data["power_factor"] <= 1:
        errors.append("Invalid power factor")

    p = data["active_power"]
    q = data["reactive_power"]
    s = data["apparent_power"]

    if s <= 0:
        errors.append("Invalid apparent power")

    if p > s + 0.01:
        errors.append("Active power exceeds apparent power")

    if not math.isclose(
        p**2 + q**2,
        s**2,
        rel_tol=0.01,
        abs_tol=0.01,
    ):
        errors.append("Power triangle mismatch")

    if s > 0 and not math.isclose(
        p / s,
        data["power_factor"],
        abs_tol=0.01,
    ):
        errors.append("Power factor mismatch")

    if data["total_energy"] < 0:
        errors.append("Negative energy")

    return errors


async def test_meter(port, semaphore):

    async with semaphore:

        client = AsyncModbusTcpClient(
            HOST,
            port=port,
            timeout=3,
            retries=0,
        )

        start = time.perf_counter()

        try:

            if not await client.connect():
                raise ConnectionError("Connection failed")

            identity = await client.read_device_information(
                read_code=1,
                object_id=0,
                slave=UNIT_ID,
            )

            if identity.isError():
                raise RuntimeError(
                    "Identification failed"
                )

            model = identity.information.get(1, b"")

            if isinstance(model, bytes):
                model = model.decode(
                    "utf-8",
                    errors="replace",
                ).strip("\x00 ")

            config = CONFIGS.get(model)

            if not config:
                raise RuntimeError(
                    f"Unknown model: {model}"
                )

            response = await client.read_holding_registers(
                address=config["offset"],
                count=len(KEYS) * 2,
                slave=UNIT_ID,
            )

            if response.isError():
                raise RuntimeError(str(response))

            registers = response.registers

            if len(registers) != len(KEYS) * 2:
                raise RuntimeError(
                    "Incomplete register response"
                )

            readings = {}

            for index, key in enumerate(KEYS):

                offset = index * 2

                readings[key] = decode_float(
                    registers[offset:offset + 2],
                    config["word_order"],
                )

            errors = validate_readings(readings)

            return {
                "port": port,
                "manufacturer": config["manufacturer"],
                "model": model,
                "success": not errors,
                "readings": readings,
                "errors": errors,
                "response_ms": (
                    time.perf_counter() - start
                ) * 1000,
            }

        except Exception as error:

            return {
                "port": port,
                "success": False,
                "errors": [str(error)],
            }

        finally:
            client.close()


async def main():

    start = time.perf_counter()

    semaphore = asyncio.Semaphore(
        MAX_CONCURRENCY
    )

    results = await asyncio.gather(
        *[
            test_meter(
                START_PORT + index,
                semaphore,
            )
            for index in range(TOTAL_METERS)
        ]
    )

    passed = [
        result for result in results
        if result["success"]
    ]

    failed = [
        result for result in results
        if not result["success"]
    ]

    for result in results:

        if not result["success"]:

            print(
                f"FAILED | Port {result['port']} | "
                f"{result['errors']}"
            )

            continue

        data = result["readings"]

        print(
            f"PASSED | {result['port']} | "
            f"{result['manufacturer']} | "
            f"V: {data['voltage_l1']:.2f} | "
            f"I: {data['current_l1']:.2f} | "
            f"P: {data['active_power']:.2f} kW | "
            f"Q: {data['reactive_power']:.2f} kVAr | "
            f"S: {data['apparent_power']:.2f} kVA | "
            f"PF: {data['power_factor']:.3f}"
        )

    print("\n========== VALIDATION SUMMARY ==========")

    print(f"Total meters : {TOTAL_METERS}")
    print(f"Passed       : {len(passed)}")
    print(f"Failed       : {len(failed)}")

    print(
        f"Parameters validated: "
        f"{len(passed) * len(KEYS)}"
    )

    print(
        f"Total test time: "
        f"{time.perf_counter() - start:.2f} seconds"
    )

    distribution = Counter(
        result["manufacturer"]
        for result in passed
    )

    for manufacturer, count in distribution.items():
        print(f"{manufacturer}: {count}")


if __name__ == "__main__":
    asyncio.run(main())