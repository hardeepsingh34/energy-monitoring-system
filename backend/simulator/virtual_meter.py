import asyncio
import random
import struct
import math
import time

from pymodbus.datastore import (
    ModbusSequentialDataBlock,
    ModbusSlaveContext,
    ModbusServerContext
)

from pymodbus.device import ModbusDeviceIdentification
from pymodbus.server import StartAsyncTcpServer


class VirtualEnergyMeter:

    def __init__(
    self,
    meter_id,
    port,
    manufacturer,
    model,
    base_current,
    register_offset=0,
    word_order="big"
    ):

        self.meter_id = meter_id
        self.port = port
        self.manufacturer = manufacturer
        self.model = model
        self.base_current = base_current

        self.register_offset = register_offset
        self.word_order = word_order

        self.total_energy = 1000.0
        self.last_update = time.monotonic()

        self.store = ModbusSlaveContext(
            hr=ModbusSequentialDataBlock(
                0, [0] * 500
        )
        )

        self.context = ModbusServerContext(
            slaves=self.store,
            single=True
        )

        self.identity = ModbusDeviceIdentification()

        self.identity.VendorName = manufacturer
        self.identity.ProductCode = model
        self.identity.ProductName = model
        self.identity.ModelName = model
        self.identity.MajorMinorRevision = "1.0"


    def float_to_registers(self, value):

        packed = struct.pack(">f", float(value))

        registers = list(
            struct.unpack(">HH", packed)
        )

        if self.word_order == "little":

            registers.reverse()

        return registers

    def generate_readings(self):

        voltage_l1 = random.uniform(230, 242)
        voltage_l2 = random.uniform(230, 242)
        voltage_l3 = random.uniform(230, 242)

        current_l1 = self.base_current + random.uniform(-2, 2)
        current_l2 = self.base_current + random.uniform(-2, 2)
        current_l3 = self.base_current + random.uniform(-2, 2)

        frequency = random.uniform(49.8, 50.2)
        power_factor = random.uniform(0.90, 0.99)

        apparent_power = (
            voltage_l1 * current_l1
            + voltage_l2 * current_l2
            + voltage_l3 * current_l3
        ) / 1000

        active_power = (
            apparent_power * power_factor
        )

        reactive_power = math.sqrt(
            max(
                apparent_power ** 2
                - active_power ** 2,
                0
            )
        )

        now = time.monotonic()
        elapsed = now - self.last_update
        self.last_update = now

        self.total_energy += (
            active_power * elapsed / 3600
        )

        return [
            voltage_l1,
            voltage_l2,
            voltage_l3,
            current_l1,
            current_l2,
            current_l3,
            frequency,
            power_factor,
            active_power,
            reactive_power,
            apparent_power,
            self.total_energy
        ]

    def update_registers(self):

        readings = self.generate_readings()

        registers = []

        for value in readings:

            registers.extend(
                self.float_to_registers(value)
            )

        self.store.setValues(
            3,
            self.register_offset,
            registers
        )

        return readings

    async def update_loop(self):

        while True:

            readings = self.update_registers()

            print(
                f"{self.meter_id} | "
                f"Port: {self.port} | "
                f"Voltage: {readings[0]:.2f} V | "
                f"Current: {readings[3]:.2f} A | "
                f"Power: {readings[8]:.2f} kW | "
                f"Energy: {readings[11]:.4f} kWh"
            )

            await asyncio.sleep(1)

    async def start(self):

        print(
            f"Starting {self.meter_id} "
            f"on 127.0.0.1:{self.port}"
        )

        self.update_registers()

        update_task = asyncio.create_task(
            self.update_loop()
        )

        try:

            await StartAsyncTcpServer(
                context=self.context,
                identity=self.identity,
                address=("127.0.0.1", self.port)
            )

        finally:

            update_task.cancel()

            await asyncio.gather(
                update_task,
                return_exceptions=True
            )