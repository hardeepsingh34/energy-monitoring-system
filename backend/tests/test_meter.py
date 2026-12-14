import struct

from pymodbus.client import ModbusTcpClient


def registers_to_float(registers):

    packed = struct.pack(
        ">HH",
        registers[0],
        registers[1]
    )

    return struct.unpack(">f", packed)[0]


parameters = [
    "Voltage L1",
    "Voltage L2",
    "Voltage L3",
    "Current L1",
    "Current L2",
    "Current L3",
    "Frequency",
    "Power Factor",
    "Active Power",
    "Reactive Power",
    "Apparent Power",
    "Total Energy"
]


for port in [1502, 1503, 1504]:

    client = ModbusTcpClient(
        host="127.0.0.1",
        port=port,
        timeout=2
    )

    print(f"\n===== METER ON PORT {port} =====")

    try:

        if not client.connect():

            print("Connection failed.")
            continue

        print("Connected successfully!")

        response = client.read_holding_registers(
            address=0,
            count=24,
            slave=1
        )

        if response.isError():

            print(f"Read error: {response}")
            continue

        registers = response.registers

        for index, parameter in enumerate(parameters):

            offset = index * 2

            value = registers_to_float(
                registers[offset:offset + 2]
            )

            print(f"{parameter}: {value:.4f}")

    finally:

        client.close()