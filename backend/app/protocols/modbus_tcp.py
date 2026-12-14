
import math
import struct

from pymodbus.client import AsyncModbusTcpClient


class ModbusTCPReader:

    DATA_TYPES = {
        "float32": (2, "f"),
        "float64": (4, "d"),
        "uint16": (1, "H"),
        "int16": (1, "h"),
        "uint32": (2, "I"),
        "int32": (2, "i"),
        "uint64": (4, "Q"),
        "int64": (4, "q")
    }

    def __init__(self, device, driver):

        self.device = device
        self.driver = driver

        self.ip_address = device["ip_address"]
        self.port = device.get("port", 502)
        self.unit_id = device.get("unit_id", 1)

        self.client = AsyncModbusTcpClient(
            host=self.ip_address,
            port=self.port,
            timeout=2,
            retries=0
        )

    async def connect(self):

        if not self.client.connected:

            connected = await self.client.connect()

            if not connected:
                raise ConnectionError(
                    "Unable to connect to meter"
                )

        return True

    def disconnect(self):

        self.client.close()

    def get_register_size(self, data_type):

        if data_type not in self.DATA_TYPES:
            raise ValueError(
                f"Unsupported data type: {data_type}"
            )

        return self.DATA_TYPES[data_type][0]

    def decode_registers(
        self,
        registers,
        data_type,
        word_order="big",
        byte_order="big"
    ):

        size, fmt = self.DATA_TYPES[data_type]

        if len(registers) != size:
            raise ValueError("Invalid register count")

        words = list(registers)

        if word_order == "little":
            words.reverse()

        raw = b""

        for word in words:

            raw += word.to_bytes(
                2,
                byteorder=byte_order
            )

        return struct.unpack(
            ">" + fmt,
            raw
        )[0]

    def get_read_blocks(self):

        # Use explicitly configured blocks if available.

        blocks = self.driver.get("read_blocks")

        if blocks:
            return blocks

        # Backward compatibility with existing drivers.

        registers = self.driver["registers"]

        if not registers:
            raise ValueError("Driver has no registers")

        start_address = min(
            item["address"]
            for item in registers.values()
        )

        end_address = max(
            item["address"] +
            self.get_register_size(
                item.get(
                    "data_type",
                    self.driver.get("data_type", "float32")
                )
            )
            for item in registers.values()
        )

        count = end_address - start_address

        if count > 125:
            raise ValueError(
                "Register range exceeds 125. "
                "Configure read_blocks in the driver."
            )

        return [
            {
                "address": start_address,
                "count": count
            }
        ]

    async def read_block(self, address, count):

        if not 1 <= count <= 125:
            raise ValueError("Invalid block size")

        if address < 0 or address + count > 65536:
            raise ValueError("Invalid register address")

        function_code = self.driver.get(
            "function_code", 3
        )

        if function_code == 3:

            response = await self.client.read_holding_registers(
                address=address,
                count=count,
                slave=self.unit_id
            )

        elif function_code == 4:

            response = await self.client.read_input_registers(
                address=address,
                count=count,
                slave=self.unit_id
            )

        else:

            raise ValueError(
                f"Unsupported function code: {function_code}"
            )

        if response.isError():

            raise RuntimeError(
                f"Modbus read failed at address "
                f"{address}, count {count}: {response}"
            )

        if len(response.registers) != count:
            raise RuntimeError(
                "Incomplete Modbus register response"
            )

        return response.registers

    def calculate_parameters(self, readings):

        calculated = self.driver.get(
            "calculated_parameters", {}
        )

        for name, config in calculated.items():

            sources = config["sources"]
            operation = config["operation"]

            values = []

            for source in sources:

                reading = readings.get(source, {})
                value = reading.get("value")

                if (
                    reading.get("quality") != "good"
                    or value is None
                    or not math.isfinite(value)
                ):
                    break

                values.append(value)

            if (
                not sources
                or len(values) != len(sources)
            ):

                readings[name] = {
                    "value": None,
                    "unit": config.get("unit", ""),
                    "quality": "unavailable"
                }

                continue

            if operation == "average":

                value = sum(values) / len(values)

            elif operation == "sum":

                value = sum(values)

            else:

                raise ValueError(
                    f"Unsupported operation: {operation}"
                )

            readings[name] = {
                "value": round(value, 6),
                "unit": config.get("unit", ""),
                "quality": "good"
            }

        return readings

    async def read_all(self):

        await self.connect()

        register_cache = {}
        readings = {}

        blocks = self.get_read_blocks()

        # Read sequentially using one persistent connection.

        for block in blocks:

            address = block["address"]
            count = block["count"]

            registers = await self.read_block(
                address,
                count
            )

            for index, value in enumerate(registers):

                register_cache[address + index] = value

        # Decode each parameter using the register cache.

        for name, config in self.driver["registers"].items():

            address = config["address"]

            data_type = config.get(
                "data_type",
                self.driver.get("data_type", "float32")
            )

            word_order = config.get(
                "word_order",
                self.driver.get("word_order", "big")
            )

            byte_order = config.get(
                "byte_order",
                self.driver.get("byte_order", "big")
            )

            unit = config.get("unit", "")

            size = self.get_register_size(data_type)

            try:

                registers = [
                    register_cache[address + index]
                    for index in range(size)
                ]

                value = self.decode_registers(
                    registers,
                    data_type,
                    word_order,
                    byte_order
                )

                scale = config.get("scale", 1)
                offset = config.get("offset", 0)

                value = value * scale + offset

                if not math.isfinite(value):
                    raise ValueError("Non-finite value")

                readings[name] = {
                    "value": round(value, 6),
                    "unit": unit,
                    "quality": "good"
                }

            except (KeyError, ValueError, struct.error, OverflowError):

                readings[name] = {
                    "value": None,
                    "unit": unit,
                    "quality": "invalid"
                }

        return self.calculate_parameters(readings)
