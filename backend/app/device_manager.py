import asyncio

from app.discovery.protocol_detector import ProtocolDetector
from app.discovery.device_identifier import DeviceIdentifier


class DeviceManager:

    def __init__(
        self,
        driver_registry,
        connection_manager
    ):

        self.driver_registry = driver_registry
        self.connection_manager = connection_manager

        self.protocol_detector = ProtocolDetector(
            timeout=2
        )

        self.device_identifier = DeviceIdentifier(
            timeout=2
        )

        self.scan_lock = asyncio.Lock()

        self.discovered_devices = []

    async def check_port(self, ip_address, port):

        writer = None

        try:

            _, writer = await asyncio.wait_for(
                asyncio.open_connection(
                    ip_address,
                    port
                ),
                timeout=0.5
            )

            return {
                "ip_address": ip_address,
                "port": port
            }

        except (OSError, asyncio.TimeoutError):

            return None

        finally:

            if writer:

                writer.close()

                try:
                    await writer.wait_closed()
                except OSError:
                    pass

    async def discover_device(self, endpoint):

        ip_address = endpoint["ip_address"]
        port = endpoint["port"]

        protocol = (
            await self.protocol_detector.detect_modbus(
                ip_address,
                port,
                unit_id=1
            )
        )

        if protocol is None:

            return None

        device = await self.device_identifier.identify(
            ip_address,
            port,
            unit_id=1
        )

        driver = self.driver_registry.match_device(
            device
        )

        if driver is None:

            return {
                **device,
                "supported": False,
                "driver_id": None,
                "registered": False
            }

        device_id = (
            self.connection_manager.register_device(
                device=device,
                driver=driver
            )
        )

        return {
            **device,
            "device_id": device_id,
            "supported": True,
            "driver_id": driver["driver_id"],
            "registered": True
        }
    async def register_manual_device(
        self,
        ip_address,
        port,
        unit_id,
        manufacturer,
        model_name
    ):

        device = {
            "ip_address": ip_address,
            "port": port,
            "unit_id": unit_id,
            "protocol": "Modbus TCP",
            "manufacturer": manufacturer,
            "model_name": model_name,
            "status": "manually_identified"
        }

        driver = self.driver_registry.match_device(device)

        if not driver:
            raise ValueError(
                f"No driver found for {manufacturer} {model_name}"
            )

        endpoint = await self.check_port(
            ip_address,
            port
        )

        if not endpoint:
            raise ConnectionError(
                f"Cannot connect to {ip_address}:{port}"
            )

        # Register with the existing connection manager

        device_id = self.connection_manager.register_device(
            device=device,
            driver=driver
        )

        return {
            **device,
            "device_id": device_id,
            "driver_id": driver["driver_id"],
            "supported": True,
            "registered": True
        }
    
    async def scan_virtual_devices(self):

        async with self.scan_lock:

            start_port = 1502
            end_port = 1601

            print(
                f"Scanning virtual ports "
                f"{start_port} to {end_port}"
            )

            endpoints = await asyncio.gather(
                *(
                    self.check_port("127.0.0.1", port)
                    for port in range(
                        start_port,
                        end_port + 1,
                    )
                    )
                )

        endpoints = [
            endpoint
            for endpoint in endpoints
            if endpoint is not None
        ]

        print(
            f"Open endpoints found: {len(endpoints)}"
        )

        semaphore = asyncio.Semaphore(20)

        async def discover(endpoint):

            async with semaphore:
                return await self.discover_device(
                    endpoint
                )

        results = await asyncio.gather(
            *(
                discover(endpoint)
                for endpoint in endpoints
            )
        )

        devices = [
            device
            for device in results
            if device is not None
        ]

        self.discovered_devices = devices

        supported = sum(
            1 for device in devices
            if device.get("supported")
        )

        print(f"Discovered devices: {len(devices)}")
        print(f"Supported devices: {supported}")

        return {
            "scan_completed": True,
            "discovered_devices": len(devices),
            "supported_devices": supported,
            "unsupported_devices": (
                len(devices) - supported
            ),
            "devices": devices,
        }
    
    def get_discovered_devices(self):

        return self.discovered_devices

    def get_registered_devices(self):

        return (
            self.connection_manager.get_latest_data()
        )