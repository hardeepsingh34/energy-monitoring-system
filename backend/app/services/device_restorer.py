import logging

from sqlalchemy import select

from app.database import AsyncSessionLocal
from app.models.device import Device


logger = logging.getLogger(__name__)


class DeviceRestorer:

    def __init__(
        self,
        driver_registry,
        connection_manager
    ):

        self.driver_registry = driver_registry

        self.connection_manager = connection_manager

    async def load_devices(self):

        async with AsyncSessionLocal() as session:

            statement = select(Device).where(
                Device.enabled.is_(True)
            )

            result = await session.execute(statement)

            return result.scalars().all()

    async def restore_devices(self):

        print("\nRestoring registered devices...")

        devices = await self.load_devices()

        restored = 0
        skipped = 0
        failed = 0

        for device in devices:

            try:

                driver = self.driver_registry.find_driver(
                    device.manufacturer,
                    device.model
                )

                if not driver:

                    skipped += 1

                    print(
                        f"Skipped: {device.device_name}"
                        " | Driver not found"
                    )

                    continue

                if driver["driver_id"] != device.driver_id:

                    skipped += 1

                    print(
                        f"Skipped: {device.device_name}"
                        " | Driver mismatch"
                    )

                    continue

                device_data = {

                    "ip_address": str(device.ip_address),

                    "port": device.port,

                    "unit_id": device.unit_id,

                    "protocol": device.protocol,

                    "manufacturer": device.manufacturer,

                    "model_name": device.model,

                    "device_name": device.device_name,

                    "database_device_id": str(
                        device.device_id
                    ),

                    "status": "restored"
                }

                device_id = (
                    self.connection_manager.register_device(
                        device_data,
                        driver
                    )
                )

                restored += 1

                print(
                    f"Restored: {device.device_name}"
                    f" | Endpoint: {device_id}"
                    f" | Driver: {device.driver_id}"
                )

            except Exception:

                failed += 1

                logger.exception(
                    "Failed to restore device %s",
                    device.device_name
                )

        summary = {

            "total_devices": len(devices),

            "restored_devices": restored,

            "skipped_devices": skipped,

            "failed_devices": failed
        }

        print("\nDevice restoration completed.")

        print(f"Total devices: {len(devices)}")
        print(f"Restored: {restored}")
        print(f"Skipped: {skipped}")
        print(f"Failed: {failed}")

        return summary