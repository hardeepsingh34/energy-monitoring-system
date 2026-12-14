import asyncio
import multiprocessing
import time

from virtual_meter import VirtualEnergyMeter


METER_CONFIGS = [
    {
        "meter_id": "EM001",
        "port": 1502,
        "manufacturer": "Virtual Schneider",
        "model": "SIM-PM5560",
        "base_current": 25,
        "register_offset": 0,
        "word_order": "big"
    },
    {
        "meter_id": "EM002",
        "port": 1503,
        "manufacturer": "Virtual Siemens",
        "model": "SIM-PAC3200",
        "base_current": 18,
        "register_offset": 100,
        "word_order": "little"
    },
    {
        "meter_id": "EM003",
        "port": 1504,
        "manufacturer": "Virtual ABB",
        "model": "SIM-M4M20",
        "base_current": 32,
        "register_offset": 200,
        "word_order": "big"
    }
]

def run_meter(config):

    meter = VirtualEnergyMeter(**config)

    try:

        asyncio.run(meter.start())

    except KeyboardInterrupt:

        pass


def main():

    processes = []

    print("\n===== VIRTUAL ENERGY METER SYSTEM =====\n")

    try:

        for config in METER_CONFIGS:

            process = multiprocessing.Process(
                target=run_meter,
                args=(config,),
                name=config["meter_id"]
            )

            process.start()

            processes.append(process)

            print(
                f"Started {config['meter_id']} | "
                f"PID: {process.pid} | "
                f"Port: {config['port']} | "
                f"Model: {config['model']}",
                flush=True
            )

        print("\nAll meter processes started.\n")

        while True:

            for process in processes:

                if not process.is_alive():

                    print(
                        f"Meter process {process.name} "
                        f"stopped unexpectedly. "
                        f"Exit code: {process.exitcode}"
                    )

                    return

            time.sleep(1)

    except KeyboardInterrupt:

        print("\nStopping virtual meters...")

    finally:

        for process in processes:

            if process.is_alive():

                process.terminate()

        for process in processes:

            process.join()

        print("All virtual meter processes stopped.")


if __name__ == "__main__":

    multiprocessing.freeze_support()

    main()