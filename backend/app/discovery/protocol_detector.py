from pymodbus.client import AsyncModbusTcpClient
from pymodbus.exceptions import ModbusException


class ProtocolDetector:

    def __init__(self, timeout=2):

        self.timeout = timeout

    async def detect_modbus(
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

        try:

            connected = await client.connect()

            if not connected:

                return None

            response = await client.read_device_information(
                read_code=1,
                object_id=0,
                slave=unit_id
            )

            # Successful device identification
            if not response.isError():

                return {
                    "ip_address": ip,
                    "port": port,
                    "protocol": "Modbus TCP",
                    "unit_id": unit_id,
                    "status": "verified",
                    "identification_supported": True
                }

            # A valid Modbus exception response can
            # confirm the protocol even when device
            # identification is unsupported.
            if hasattr(response, "exception_code"):

                return {
                    "ip_address": ip,
                    "port": port,
                    "protocol": "Modbus TCP",
                    "unit_id": unit_id,
                    "status": "verified",
                    "identification_supported": False
                }

            return None

        except (ModbusException, OSError, TimeoutError):

            return None

        finally:

            client.close()