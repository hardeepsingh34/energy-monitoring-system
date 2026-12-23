import asyncio

from app.discovery.protocol_detector import ProtocolDetector
from app.discovery.device_identifier import DeviceIdentifier


class DeviceManager:

    def __init__(self, driver_registry, connection_manager):

        self.discovery_semaphore = asyncio.Semaphore(25)
        self.driver_registry = driver_registry
        self.connection_manager = connection_manager

        self.protocol_detector = ProtocolDetector(timeout=2)
        self.device_identifier = DeviceIdentifier(timeout=2)

        self.scan_lock = asyncio.Lock()
        self.discovered_devices = []

    async def check_port(self, ip_address, port):

        try:

            reader, writer = await asyncio.wait_for(
                asyncio.open_connection(ip_address, port),
                timeout=0.5
            )

            writer.close()
            await writer.wait_closed()

            return {
                "ip_address": ip_address,
                "port": port
            }

        except (OSError, asyncio.TimeoutError):

            return None

    async def discover_device(self, endpoint):

        ip_address = endpoint["ip_address"]
        port = endpoint["port"]

        protocol = await self.protocol_detector.detect_modbus(
            ip=ip_address,
            port=port,
            unit_id=1
        )

        if not protocol:
            return None

        device = await self.device_identifier.identify(
            ip=ip_address,
            port=port,
            unit_id=1
        )

        driver = self.driver_registry.match_device(device)

        if not driver:

            return {
                **device,
                "supported": False,
                "driver_id": None,
                "registered": False
            }

        device_id = self.connection_manager.register_device(
            device,
            driver
        )

        return {
            **device,
            "device_id": device_id,
            "supported": True,
            "driver_id": driver["driver_id"],
            "registered": True
        }

    async def scan_virtual_devices(self):

        async with self.scan_lock:

            endpoints = await asyncio.gather(
                *[
                    self.limited_check_port(
                        "127.0.0.1",
                        port
                    )
                    for port in range(1502, 1602)
                ]
            )

            endpoints = [
                endpoint
                for endpoint in endpoints
                if endpoint is not None
            ]

            devices = await asyncio.gather(
                *[
                    self.limited_discover_device(endpoint)
                    for endpoint in endpoints
                ]
            )

            self.discovered_devices = [
                device
                for device in devices
                if device is not None
            ]

            self.discovered_devices.sort(
                key=lambda device: device["port"]
            )

            supported = sum(
                1
                for device in self.discovered_devices
                if device["supported"]
            )

            return {
                "scan_completed": True,
                "scanned_ports": 100,
                "reachable_endpoints": len(endpoints),
                "discovered_devices": len(
                    self.discovered_devices
                ),
                "supported_devices": supported,
                "unsupported_devices": (
                    len(self.discovered_devices) - supported
                ),
                "devices": self.discovered_devices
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
                    f"No driver found for "
                    f"{manufacturer} {model_name}"
                )

            endpoint = await self.check_port(
                ip_address,
                port
            )

            if not endpoint:

                raise ConnectionError(
                    f"Cannot connect to {ip_address}:{port}"
                )

            device_id = self.connection_manager.register_device(
                device,
                driver
            )

            print(
                f"Manually registered: {manufacturer} "
                f"{model_name} | {device_id}"
            )

            return {
                **device,
                "device_id": device_id,
                "driver_id": driver["driver_id"],
                "supported": True,
                "registered": True
            }

    async def limited_check_port(self, ip_address, port):

        async with self.discovery_semaphore:

            return await self.check_port(
                ip_address,
                port
            )


    async def limited_discover_device(self, endpoint):

        async with self.discovery_semaphore:

            return await self.discover_device(
                endpoint
            )

    def get_discovered_devices(self):

        return self.discovered_devices

    def get_registered_devices(self):

        return self.connection_manager.get_latest_data()
