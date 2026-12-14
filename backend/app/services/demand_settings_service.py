from uuid import UUID

from fastapi import HTTPException

from sqlalchemy import func, delete
from sqlalchemy.dialects.postgresql import insert

from app.database import AsyncSessionLocal
from app.models.device import Device
from app.models.demand_settings import DemandSettings

from app.schemas.demand_settings_schema import (
    DemandSettingsInput,
)


class DemandSettingsService:

    async def validate_device(self, session, device_id):

        device = await session.get(Device, device_id)

        if device is None:
            raise HTTPException(
                status_code=404,
                detail="Meter not found",
            )

        return device

    async def get_settings(self, device_id: UUID):

        async with AsyncSessionLocal() as session:

            await self.validate_device(
                session,
                device_id,
            )

            settings = await session.get(
                DemandSettings,
                device_id,
            )

            if settings is None:

                return {
                    "device_id": str(device_id),
                    "configured": False,
                    "contract_demand": None,
                    "unit": "kW",
                    "warning_percent": 80.0,
                    "critical_percent": 95.0,
                    "updated_at": None,
                }

            return {
                "device_id": str(device_id),
                "configured": True,
                "contract_demand": settings.contract_demand,
                "unit": "kW",
                "warning_percent": settings.warning_percent,
                "critical_percent": settings.critical_percent,
                "updated_at": settings.updated_at.isoformat(),
            }

    async def save_settings(
        self,
        device_id: UUID,
        payload: DemandSettingsInput,
    ):

        async with AsyncSessionLocal() as session:

            await self.validate_device(
                session,
                device_id,
            )

            values = {
                "device_id": device_id,
                "contract_demand": payload.contract_demand,
                "warning_percent": payload.warning_percent,
                "critical_percent": payload.critical_percent,
            }

            statement = insert(
                DemandSettings
            ).values(**values)

            statement = statement.on_conflict_do_update(
                index_elements=[
                    DemandSettings.device_id
                ],
                set_={
                    "contract_demand":
                        statement.excluded.contract_demand,

                    "warning_percent":
                        statement.excluded.warning_percent,

                    "critical_percent":
                        statement.excluded.critical_percent,

                    "updated_at": func.now(),
                },
            )

            await session.execute(statement)

            await session.commit()

        return await self.get_settings(device_id)

    async def delete_settings(self, device_id: UUID):

        async with AsyncSessionLocal() as session:

            await self.validate_device(
                session,
                device_id,
            )

            await session.execute(
                delete(DemandSettings).where(
                    DemandSettings.device_id == device_id
                )
            )

            await session.commit()

        return await self.get_settings(device_id)

    @staticmethod
    def calculate_status(
        maximum_demand,
        settings,
    ):

        contract = settings.get("contract_demand")

        if not settings.get("configured") or not contract:

            return {
                "utilization_percent": None,
                "remaining_capacity": None,
                "status": "not_configured",
            }

        if maximum_demand is None:

            return {
                "utilization_percent": None,
                "remaining_capacity": None,
                "status": "unavailable",
            }

        utilization = (
            maximum_demand / contract
        ) * 100

        if utilization >= 100:
            status = "limit_reached"

        elif utilization >= settings["critical_percent"]:
            status = "critical"

        elif utilization >= settings["warning_percent"]:
            status = "warning"

        else:
            status = "normal"

        return {
            "utilization_percent": round(utilization, 2),

            "remaining_capacity": round(
                contract - maximum_demand,
                3,
            ),

            "status": status,
        }