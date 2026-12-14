
import math

from datetime import date

from fastapi import HTTPException

from sqlalchemy import select, func

from sqlalchemy.dialects.postgresql import insert

from app.database import AsyncSessionLocal

from app.models.device import Device

from app.models.energy_baseline import EnergyBaseline

from app.models.shift_production_record import (
    ShiftProductionRecord,
)

from app.services.shift_resolver_service import (
    ShiftResolverService,
)

from app.services.shift_analytics_service import (
    ShiftAnalyticsService,
)


class ShiftPerformanceService:

    def __init__(self):

        self.resolver = ShiftResolverService()

        self.analytics = ShiftAnalyticsService()


    # =====================================
    # NUMBER VALIDATION
    # =====================================

    @staticmethod
    def valid_number(value):

        return (
            isinstance(value, (int, float))
            and not isinstance(value, bool)
            and math.isfinite(value)
        )


    @classmethod
    def rounded(cls, value, digits=3):

        if not cls.valid_number(value):
            return None

        return round(value, digits)


    # =====================================
    # VALIDATE DEVICE
    # =====================================

    async def validate_device(
        self,
        session,
        device_id,
    ):

        device = await session.get(
            Device,
            device_id,
        )

        if device is None:

            raise HTTPException(
                status_code=404,
                detail="Device not found",
            )


    # =====================================
    # SAVE SHIFT PRODUCTION
    # =====================================

    async def save_production(
        self,
        device_id,
        payload,
    ):

        shift = await self.resolver.get_selected_shift(
            payload.shift_id,
            payload.shift_date,
        )

        if shift["status"] == "upcoming":

            raise HTTPException(
                status_code=400,
                detail=(
                    "Cannot enter production "
                    "for an upcoming shift"
                ),
            )

        async with AsyncSessionLocal() as session:

            await self.validate_device(
                session,
                device_id,
            )

            statement = insert(
                ShiftProductionRecord
            ).values(

                device_id=device_id,

                shift_id=payload.shift_id,

                shift_date=payload.shift_date,

                production_mt=payload.production_mt,

                source="manual",

                remarks=payload.remarks,

            )

            statement = statement.on_conflict_do_update(

                index_elements=[
                    "device_id",
                    "shift_id",
                    "shift_date",
                ],

                set_={

                    "production_mt": (
                        payload.production_mt
                    ),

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

            "shift_id": str(payload.shift_id),

            "shift_date": (
                payload.shift_date.isoformat()
            ),

            "production_mt": payload.production_mt,

            "source": "manual",
        }


    # =====================================
    # GET PRODUCTION AND BASELINE
    # =====================================

    async def get_configuration(
        self,
        device_id,
        shift_id,
        shift_date,
    ):

        from uuid import UUID

        async with AsyncSessionLocal() as session:

            await self.validate_device(
                session,
                device_id,
            )

            production = await session.get(

                ShiftProductionRecord,

                (
                    device_id,
                    UUID(str(shift_id)),
                    shift_date,
                ),
            )

            query = (

                select(EnergyBaseline)

                .where(
                    EnergyBaseline.device_id
                    == device_id,

                    EnergyBaseline.effective_from
                    <= shift_date,
                )

                .order_by(
                    EnergyBaseline.effective_from.desc()
                )

                .limit(1)
            )

            result = await session.execute(query)

            baseline = result.scalar_one_or_none()

            return {

                "production_mt": (
                    production.production_mt
                    if production
                    else None
                ),

                "production_source": (
                    production.source
                    if production
                    else None
                ),

                "production_updated_at": (
                    production.updated_at
                    if production
                    else None
                ),

                "baseline_kwh_per_mt": (
                    baseline.baseline_kwh_per_mt
                    if baseline
                    else None
                ),

                "baseline_effective_from": (
                    baseline.effective_from.isoformat()
                    if baseline
                    else None
                ),
            }


    # =====================================
    # CALCULATE ENERGY PERFORMANCE
    # =====================================

    async def calculate_performance(
        self,
        device_id,
        shift,
    ):

        if shift is None:

            raise HTTPException(
                status_code=404,
                detail="No applicable shift found",
            )

        shift_date = date.fromisoformat(
            shift["shift_date"]
        )

        config = await self.get_configuration(

            device_id,

            shift["shift_id"],

            shift_date,
        )

        analytics = await self.analytics.calculate_shift(

            device_id,

            shift,
        )

        consumption = analytics["consumption"]

        actual_energy = consumption.get("value")

        energy_quality = consumption.get("quality")

        coverage = consumption.get(
            "coverage_percent"
        )

        production = config["production_mt"]

        baseline = config["baseline_kwh_per_mt"]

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

        specific_energy = None

        expected_energy = None

        energy_saved = None

        savings_percent = None

        if valid_production and valid_baseline:

            expected_energy = (
                production * baseline
            )

        if energy_quality == "unavailable" or not valid_energy:

            status = "energy_unavailable"

        elif production is None:

            status = "production_not_configured"

        elif not valid_production:

            status = "zero_production"

        else:

            specific_energy = (
                actual_energy / production
            )

            if (
                valid_baseline
                and self.valid_number(expected_energy)
                and expected_energy > 0
            ):

                energy_saved = (
                    expected_energy - actual_energy
                )

                savings_percent = (
                    energy_saved
                    / expected_energy
                    * 100
                )

                if energy_quality == "partial":

                    status = "partial_energy_data"

                elif shift["status"] == "active":

                    status = "provisional"

                else:

                    status = "calculated"

            else:

                status = "baseline_not_configured"

        is_provisional = (
            valid_energy
            and (
                energy_quality == "partial"
                or shift["status"] == "active"
            )
        )

        reporting_ready = (
            energy_quality == "good"
            and shift["status"] == "completed"
            and valid_energy
            and valid_production
            and valid_baseline
            and self.valid_number(savings_percent)
        )

        status = "energy_unavailable"

        if energy_quality == "partial":

                status = "partial_energy_data"

        elif not valid_energy:

                status = "energy_unavailable"

        elif production is None:

                status = "production_not_configured"

        elif not valid_production:

                status = "zero_production"

        else:

                specific_energy = (
                    actual_energy / production
            )

        if (
                valid_baseline
                and self.valid_number(expected_energy)
                and expected_energy > 0
            ):

                energy_saved = (
                    expected_energy - actual_energy
                )

                savings_percent = (
                    energy_saved
                    / expected_energy
                    * 100
                )

                status = (
                    "provisional"
                    if shift["status"] == "active"
                    else "calculated"
                )

        else:

                status = "baseline_not_configured"

        return {

            "device_id": str(device_id),

            "shift": shift,

            "actual_energy_kwh": (
                self.rounded(actual_energy)
            ),

            "production_mt": (
                self.rounded(production)
            ),

            "baseline_kwh_per_mt": (
                self.rounded(baseline)
            ),

            "specific_energy_kwh_per_mt": (
                self.rounded(specific_energy)
            ),

            "expected_energy_kwh": (
                self.rounded(expected_energy)
            ),

            "energy_saved_kwh": (
                self.rounded(energy_saved)
            ),

            "energy_savings_percent": (
                self.rounded(savings_percent)
            ),

            "energy_coverage_percent": coverage,

            "energy_quality": energy_quality,

            "is_provisional": is_provisional,

            "reporting_ready": reporting_ready,

            "minimum_required_coverage": 95.0,

            "calculation_basis": "recorded_energy",

            "production_source": (
                config["production_source"]
            ),

            "production_updated_at": (
                config["production_updated_at"]
            ),

            "baseline_effective_from": (
                config["baseline_effective_from"]
            ),

            "status": status,
        }


    # =====================================
    # CURRENT SHIFT PERFORMANCE
    # =====================================

    async def get_current(self, device_id):

        context = await self.resolver.get_context()

        return await self.calculate_performance(

            device_id,

            context["current_shift"],
        )


    # =====================================
    # PREVIOUS SHIFT PERFORMANCE
    # =====================================

    async def get_previous(self, device_id):

        context = await self.resolver.get_context()

        return await self.calculate_performance(

            device_id,

            context["previous_shift"],
        )


    # =====================================
    # SELECTED SHIFT PERFORMANCE
    # =====================================

    async def get_selected(
        self,
        device_id,
        shift_id,
        shift_date,
    ):

        shift = await self.resolver.get_selected_shift(

            shift_id,

            shift_date,
        )

        return await self.calculate_performance(

            device_id,

            shift,
        )
