
import math

from datetime import datetime
from zoneinfo import ZoneInfo

from fastapi import HTTPException

from sqlalchemy import select, func
from sqlalchemy.dialects.postgresql import insert

from app.database import AsyncSessionLocal

from app.models.device import Device
from app.models.production_record import ProductionRecord
from app.models.energy_baseline import EnergyBaseline

from app.services.master_dashboard_service import (
    MasterDashboardService,
)


class EnergyPerformanceService:

    def __init__(self):

        self.timezone = ZoneInfo("Asia/Kolkata")

        self.master_dashboard = MasterDashboardService()


    def today(self):

        return datetime.now(self.timezone).date()


    @staticmethod
    def valid_number(value):

        return (
            isinstance(value, (int, float))
            and not isinstance(value, bool)
            and math.isfinite(value)
        )


    async def validate_device(self, session, device_id):

        device = await session.get(Device, device_id)

        if device is None:

            raise HTTPException(
                status_code=404,
                detail="Meter not found",
            )

        return device


    # =====================================
    # SAVE PRODUCTION
    # =====================================

    async def save_production(self, device_id, payload):

        if payload.production_date > self.today():

            raise HTTPException(
                status_code=400,
                detail="Future production dates are not allowed",
            )

        async with AsyncSessionLocal() as session:

            await self.validate_device(
                session,
                device_id,
            )

            statement = insert(ProductionRecord).values(
                device_id=device_id,
                production_date=payload.production_date,
                production_mt=payload.production_mt,
                source="manual",
                remarks=payload.remarks,
            )

            statement = statement.on_conflict_do_update(
                index_elements=[
                    ProductionRecord.device_id,
                    ProductionRecord.production_date,
                ],
                set_={
                    "production_mt": payload.production_mt,
                    "source": "manual",
                    "remarks": payload.remarks,
                    "updated_at": func.now(),
                },
            )

            await session.execute(statement)

            await session.commit()

        return {
            "success": True,
            "device_id": str(device_id),
            "production_date": payload.production_date,
            "production_mt": payload.production_mt,
        }


    # =====================================
    # SAVE ENERGY BASELINE
    # =====================================

    async def save_baseline(self, device_id, payload):

        async with AsyncSessionLocal() as session:

            await self.validate_device(
                session,
                device_id,
            )

            statement = insert(EnergyBaseline).values(
                device_id=device_id,
                effective_from=payload.effective_from,
                baseline_kwh_per_mt=(
                    payload.baseline_kwh_per_mt
                ),
                remarks=payload.remarks,
            )

            statement = statement.on_conflict_do_update(
                index_elements=[
                    EnergyBaseline.device_id,
                    EnergyBaseline.effective_from,
                ],
                set_={
                    "baseline_kwh_per_mt": (
                        payload.baseline_kwh_per_mt
                    ),
                    "remarks": payload.remarks,
                    "updated_at": func.now(),
                },
            )

            await session.execute(statement)

            await session.commit()

        return {
            "success": True,
            "device_id": str(device_id),
            "effective_from": payload.effective_from,
            "baseline_kwh_per_mt": (
                payload.baseline_kwh_per_mt
            ),
        }


    # =====================================
    # GET PRODUCTION AND BASELINE
    # =====================================

    async def get_configuration(self, device_id):

        today = self.today()

        async with AsyncSessionLocal() as session:

            await self.validate_device(
                session,
                device_id,
            )

            production = await session.get(
                ProductionRecord,
                (device_id, today),
            )

            query = (
                select(EnergyBaseline)
                .where(
                    EnergyBaseline.device_id == device_id,
                    EnergyBaseline.effective_from <= today,
                )
                .order_by(
                    EnergyBaseline.effective_from.desc()
                )
                .limit(1)
            )

            baseline = await session.scalar(query)

            return {
                "production_mt": (
                    production.production_mt
                    if production else None
                ),
                "production_source": (
                    production.source
                    if production else None
                ),
                "production_updated_at": (
                    production.updated_at
                    if production else None
                ),
                "baseline_kwh_per_mt": (
                    baseline.baseline_kwh_per_mt
                    if baseline else None
                ),
                "baseline_effective_from": (
                    baseline.effective_from
                    if baseline else None
                ),
            }


    # =====================================
    # CALCULATE ENERGY PERFORMANCE
    # =====================================

    async def get_summary(self, device_id):

        today = self.today()

        configuration = await self.get_configuration(
            device_id
        )

        dashboard = await self.master_dashboard.get_summary(
            device_id
        )

        consumption = (
            dashboard.get("consumption", {})
            .get("today", {})
        )

        actual_energy = consumption.get("value")

        coverage = consumption.get("coverage")

        energy_quality = consumption.get(
            "quality",
            "unavailable",
        )

        production = configuration["production_mt"]

        baseline = configuration["baseline_kwh_per_mt"]

        specific_energy = None
        expected_energy = None
        energy_saved = None
        savings_percent = None

        status = "unavailable"

        valid_energy = (
            self.valid_number(actual_energy)
            and actual_energy >= 0
        )

        valid_production = (
            self.valid_number(production)
            and production > 0
        )

        valid_baseline = (
            self.valid_number(baseline)
            and baseline > 0
        )

        if valid_production and valid_baseline:

            expected_energy = production * baseline

        # Avoid misleading efficiency calculations
        # when historical energy coverage is incomplete.

        if (
            valid_energy
            and valid_production
            and energy_quality == "good"
        ):

            specific_energy = actual_energy / production

            status = "provisional"

            if expected_energy is not None:

                energy_saved = (
                    expected_energy - actual_energy
                )

                savings_percent = (
                    energy_saved / expected_energy
                ) * 100

        elif energy_quality == "partial":

            status = "partial_energy_data"


        def rounded(value):

            if self.valid_number(value):
                return round(value, 3)

            return None


        return {
            "device_id": str(device_id),

            "date": today.isoformat(),

            "timestamp": datetime.now(
                self.timezone
            ).isoformat(),

            "actual_energy_kwh": rounded(
                actual_energy
            ),

            "production_mt": rounded(
                production
            ),

            "baseline_kwh_per_mt": rounded(
                baseline
            ),

            "specific_energy_kwh_per_mt": rounded(
                specific_energy
            ),

            "expected_energy_kwh": rounded(
                expected_energy
            ),

            "energy_saved_kwh": rounded(
                energy_saved
            ),

            "energy_savings_percent": rounded(
                savings_percent
            ),

            "energy_coverage_percent": coverage,

            "energy_quality": energy_quality,

            "production_source": (
                configuration["production_source"]
            ),

            "production_updated_at": (
                configuration["production_updated_at"]
            ),

            "baseline_effective_from": (
                configuration["baseline_effective_from"]
            ),

            "status": status,
        }
