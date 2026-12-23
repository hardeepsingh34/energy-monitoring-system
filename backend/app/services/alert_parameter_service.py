
from uuid import UUID

from fastapi import HTTPException

from sqlalchemy import select

from app.database import AsyncSessionLocal

from app.models.device import Device

from app.services.dashboard_service import DashboardService


class AlertParameterService:

    def __init__(self, driver_registry):

        self.driver_registry = driver_registry


    # ==========================================
    # GET DRIVER
    # ==========================================

    def get_driver(self, driver_id: str):

        for driver in self.driver_registry.get_all_drivers():

            if driver["driver_id"] == driver_id:

                return driver

        raise HTTPException(
            status_code=409,
            detail=(
                f"Driver '{driver_id}' is not loaded"
            ),
        )


    # ==========================================
    # GET CONFIGURED PARAMETERS
    # ==========================================

    def get_configured_parameters(
        self,
        driver_id: str,
    ):

        driver = self.get_driver(driver_id)

        registers = driver.get("registers") or {}

        calculated = (
            driver.get("calculated_parameters") or {}
        )

        return {
            **registers,
            **calculated,
        }


    # ==========================================
    # FORMAT PARAMETER METADATA
    # ==========================================

    def format_parameter(
        self,
        name: str,
        configuration: dict,
        source: str,
    ):

        configuration = configuration or {}

        metadata = DashboardService.PARAMETERS.get(

            name,

            (
                name.replace("_", " ").title(),
                configuration.get("unit", ""),
                "additional",
                4,
            ),
        )

        return {

            "name": name,

            "label": metadata[0],

            "unit": (
                configuration.get("unit")
                or metadata[1]
            ),

            "group": metadata[2],

            "precision": metadata[3],

            "source": source,
        }


    # ==========================================
    # GET REGISTERED METERS
    # ==========================================

    async def get_meters(
        self,
        enabled_only: bool = False,
    ):

        async with AsyncSessionLocal() as session:

            query = select(Device).order_by(
                Device.device_name
            )

            if enabled_only:

                query = query.where(
                    Device.enabled.is_(True)
                )

            result = await session.execute(query)

            devices = result.scalars().all()

            loaded_drivers = {

                driver["driver_id"]

                for driver in (
                    self.driver_registry.get_all_drivers()
                )
            }

            meters = [

                {
                    "device_id": str(device.device_id),

                    "device_name": device.device_name,

                    "manufacturer": device.manufacturer,

                    "model": device.model,

                    "driver_id": device.driver_id,

                    "ip_address": str(device.ip_address),

                    "port": device.port,

                    "unit_id": device.unit_id,

                    "enabled": device.enabled,

                    "driver_available": (
                        device.driver_id in loaded_drivers
                    ),
                }

                for device in devices
            ]

            return {

                "success": True,

                "total_meters": len(meters),

                "meters": meters,
            }


    # ==========================================
    # GET DEVICE PARAMETERS
    # ==========================================

    async def get_meter_parameters(
        self,
        device_id: UUID,
    ):

        async with AsyncSessionLocal() as session:

            device = await session.get(
                Device,
                device_id,
            )

            if device is None:

                raise HTTPException(
                    status_code=404,
                    detail="Meter not found",
                )

            driver = self.get_driver(
                device.driver_id
            )

            registers = (
                driver.get("registers") or {}
            )

            calculated = (
                driver.get("calculated_parameters")
                or {}
            )

            configured = {

                **registers,

                **calculated,
            }

            # Maintain the existing dashboard
            # parameter display order.

            ordered_names = [

                name

                for name in DashboardService.PARAMETERS

                if name in configured
            ]

            ordered_names.extend(

                sorted(
                    set(configured)
                    - set(ordered_names)
                )
            )

            parameters = []

            for name in ordered_names:

                source = (

                    "calculated"

                    if name in calculated

                    else "register"
                )

                parameter = self.format_parameter(

                    name,

                    configured[name],

                    source,
                )

                parameters.append(parameter)

            groups = []

            for group_id, group_label in (
                DashboardService.GROUPS.items()
            ):

                group_parameters = [

                    parameter

                    for parameter in parameters

                    if parameter["group"] == group_id
                ]

                if group_parameters:

                    groups.append({

                        "id": group_id,

                        "label": group_label,

                        "parameters": group_parameters,
                    })

            return {

                "success": True,

                "device_id": str(device.device_id),

                "device_name": device.device_name,

                "driver_id": device.driver_id,

                "device_enabled": device.enabled,

                "total_parameters": len(parameters),

                "parameters": parameters,

                "groups": groups,
            }


    # ==========================================
    # VALIDATE PARAMETER
    # ==========================================

    def validate_parameter(
        self,
        device: Device,
        parameter: str,
    ):

        driver = self.get_driver(
            device.driver_id
        )

        registers = (
            driver.get("registers") or {}
        )

        calculated = (
            driver.get("calculated_parameters")
            or {}
        )

        configured = {

            **registers,

            **calculated,
        }

        if parameter not in configured:

            raise HTTPException(

                status_code=422,

                detail=(
                    f"Parameter '{parameter}' "
                    f"is not supported by "
                    f"{device.device_name}"
                ),
            )

        source = (

            "calculated"

            if parameter in calculated

            else "register"
        )

        return self.format_parameter(

            parameter,

            configured[parameter],

            source,
        )
