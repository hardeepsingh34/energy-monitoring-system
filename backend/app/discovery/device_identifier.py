from pymodbus.client import AsyncModbusTcpClient
from pymodbus.exceptions import ModbusException


class DeviceIdentifier:

    OBJECT_NAMES = {
        0: "manufacturer",
        1: "product_code",
        2: "firmware_version",
        3: "vendor_url",
        4: "product_name",
        5: "model_name",
        6: "application_name"
    }

    def __init__(self, timeout=2):

        self.timeout = timeout

    @staticmethod
    def decode_value(value):

        if isinstance(value, bytes):

            return value.decode(
                "utf-8",
                errors="replace"
            ).strip("\x00 ")

        return str(value)

    async def identify(
        self,
        ip,
        port=502,
        unit_id=1
    ):

        client = AsyncModbusTcpClient(
            host=ip,
            port=port,
            timeout=self.timeout,
            retries=0
        )

        device = {
            "ip_address": ip,
            "port": port,
            "unit_id": unit_id,
            "protocol": "Modbus TCP",
            "manufacturer": "Unknown",
            "product_code": "Unknown",
            "model_name": "Unknown",
            "firmware_version": "Unknown",
            "status": "unidentified"
        }

        try:

            if not await client.connect():

                device["status"] = "offline"

                return device

            information = {}

            # Read basic and regular identification
            for read_code in [1, 2]:

                try:

                    response = (
                        await client.read_device_information(
                            read_code=read_code,
                            object_id=0,
                            slave=unit_id
                        )
                    )

                    if not response.isError():

                        information.update(
                            response.information
                        )

                except (
                    ModbusException,
                    OSError,
                    TimeoutError
                ):

                    continue

            for object_id, value in information.items():

                name = self.OBJECT_NAMES.get(object_id)

                if name:

                    device[name] = self.decode_value(
                        value
                    )

            if device["model_name"] == "Unknown":

                device["model_name"] = device[
                    "product_code"
                ]

            if (
                device["manufacturer"] != "Unknown"
                and device["model_name"] != "Unknown"
            ):

                device["status"] = "identified"

            return device

        except (
            ModbusException,
            OSError,
            TimeoutError
        ) as error:

            device["error"] = str(error)

            return device

        finally:

            client.close()