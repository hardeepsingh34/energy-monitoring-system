
import math

from datetime import datetime
from zoneinfo import ZoneInfo

from sqlalchemy import text
from fastapi import HTTPException

from app.database import AsyncSessionLocal


class PeriodAnalyticsService:

    QUERY = text("""
        WITH samples AS (

            SELECT
                timestamp,
                total_energy,
                status,
                quality

            FROM meter_readings

            WHERE device_id = :device_id

              AND timestamp >=
                  :start_at - INTERVAL '15 seconds'

              AND timestamp <= :end_at

        ),

        paired AS (

            SELECT
                timestamp,
                total_energy,
                status,
                quality,

                LAG(timestamp) OVER w
                    AS previous_timestamp,

                LAG(total_energy) OVER w
                    AS previous_energy,

                LAG(status) OVER w
                    AS previous_status,

                LAG(quality) OVER w
                    AS previous_quality

            FROM samples

            WINDOW w AS (
                ORDER BY timestamp
            )

        ),

        valid_intervals AS (

            SELECT
                previous_timestamp,
                timestamp,

                total_energy - previous_energy
                    AS energy_delta,

                EXTRACT(
                    EPOCH FROM
                    timestamp - previous_timestamp
                ) AS interval_seconds

            FROM paired

            WHERE previous_timestamp IS NOT NULL

              AND status = 'online'

              AND previous_status = 'online'

              AND quality ->> 'total_energy' = 'good'

              AND previous_quality ->> 'total_energy'
                  = 'good'

              AND total_energy >= previous_energy

              AND previous_energy >= 0

              AND total_energy < 'Infinity'::float8

              AND previous_energy < 'Infinity'::float8

              AND timestamp > previous_timestamp

              AND timestamp - previous_timestamp
                  <= INTERVAL '15 seconds'

              AND timestamp > :start_at

        ),

        blocks AS (

            SELECT generate_series(

                date_bin(
                    INTERVAL '15 minutes',
                    CAST(:start_at AS timestamptz),
                    CAST(:origin AS timestamptz)
                ),

                CAST(:end_at AS timestamptz),

                INTERVAL '15 minutes'

            ) AS block_start

        ),

        intersections AS (

            SELECT
                b.block_start,

                v.energy_delta,

                v.interval_seconds,

                EXTRACT(
                    EPOCH FROM
                    LEAST(
                        v.timestamp,
                        b.block_start
                            + INTERVAL '15 minutes',
                        :end_at
                    )
                    -
                    GREATEST(
                        v.previous_timestamp,
                        b.block_start,
                        :start_at
                    )
                ) AS covered_seconds

            FROM blocks b

            JOIN valid_intervals v

              ON v.timestamp > b.block_start

             AND v.previous_timestamp <
                 b.block_start + INTERVAL '15 minutes'

        )

        SELECT
            block_start,

            SUM(
                energy_delta
                * covered_seconds
                / NULLIF(interval_seconds, 0)
            ) AS energy_kwh,

            SUM(covered_seconds)
                AS covered_seconds

        FROM intersections

        WHERE covered_seconds > 0

        GROUP BY block_start

        ORDER BY block_start
    """)


    def __init__(self):

        self.timezone = ZoneInfo("Asia/Kolkata")

        self.minimum_coverage = 95.0

        self.block_seconds = 900


    @staticmethod
    def rounded(value, digits=3):

        if value is None:
            return None

        value = float(value)

        if not math.isfinite(value):
            return None

        return round(value, digits)


    def validate_period(self, start_at, end_at):

        if (
            start_at.tzinfo is None
            or end_at.tzinfo is None
        ):

            raise HTTPException(
                status_code=400,
                detail="Timezone-aware timestamps required",
            )

        if end_at <= start_at:

            raise HTTPException(
                status_code=400,
                detail="Invalid calculation period",
            )

        if end_at > datetime.now(self.timezone):

            raise HTTPException(
                status_code=400,
                detail="Period cannot end in the future",
            )

        duration = (
            end_at - start_at
        ).total_seconds()

        if duration > 31 * 86400:

            raise HTTPException(
                status_code=400,
                detail="Maximum period is 31 days",
            )


    async def get_summary(
        self,
        device_id,
        start_at,
        end_at,
    ):

        self.validate_period(
            start_at,
            end_at,
        )

        elapsed_seconds = (
            end_at - start_at
        ).total_seconds()

        origin = datetime(
            2000, 1, 1,
            tzinfo=self.timezone,
        )

        async with AsyncSessionLocal() as session:

            result = await session.execute(
                self.QUERY,
                {
                    "device_id": device_id,
                    "start_at": start_at,
                    "end_at": end_at,
                    "origin": origin,
                },
            )

            rows = result.mappings().all()

        total_energy = 0.0

        total_covered_seconds = 0.0

        valid_demands = []

        trend = []

        from datetime import timedelta

        for row in rows:

            block_start = row["block_start"]

            block_end = (
                block_start
                + timedelta(minutes=15)
            )

            energy = float(
                row["energy_kwh"] or 0
            )

            covered_seconds = float(
                row["covered_seconds"] or 0
            )

            total_energy += energy

            total_covered_seconds += covered_seconds

            effective_start = max(
                block_start,
                start_at,
            )

            effective_end = min(
                block_end,
                end_at,
            )

            expected_seconds = max(
                0,
                (
                    effective_end - effective_start
                ).total_seconds(),
            )

            coverage = (
                min(
                    100,
                    covered_seconds
                    / expected_seconds * 100,
                )
                if expected_seconds > 0
                else 0
            )

            complete_block = (
                block_start >= start_at
                and block_end <= end_at
            )

            demand = None

            if (
                complete_block
                and coverage >= self.minimum_coverage
            ):

                demand = energy * 4

                valid_demands.append({
                    "value": demand,
                    "timestamp": block_end,
                })

            trend.append({
                "start_at": (
                    effective_start.isoformat()
                ),

                "end_at": (
                    effective_end.isoformat()
                ),

                "energy_kwh": self.rounded(energy),

                "demand_kw": self.rounded(demand),

                "coverage_percent": round(
                    coverage, 2
                ),

                "complete_block": complete_block,

                "quality": (
                    "good"
                    if coverage >= self.minimum_coverage
                    else "partial"
                ),
            })

        coverage_percent = min(
            100,
            total_covered_seconds
            / elapsed_seconds * 100,
        )

        if total_covered_seconds <= 0:

            quality = "unavailable"

        elif coverage_percent < self.minimum_coverage:

            quality = "partial"

        else:

            quality = "good"

        maximum_demand = (
            max(
                valid_demands,
                key=lambda item: item["value"],
            )
            if valid_demands
            else None
        )

        minimum_demand = (
            min(
                valid_demands,
                key=lambda item: item["value"],
            )
            if valid_demands
            else None
        )

        average_demand = (
            total_energy * 3600 / total_covered_seconds
            if total_covered_seconds > 0
            else None
            )

        average_demand_quality = quality

        return {
            "device_id": str(device_id),

            "start_at": start_at.isoformat(),

            "end_at": end_at.isoformat(),

            "elapsed_seconds": int(
                elapsed_seconds
            ),

            "consumption": {
                "value": (
                    self.rounded(total_energy)
                    if total_covered_seconds > 0
                    else None
                ),

                "unit": "kWh",

                "coverage_percent": round(
                    coverage_percent, 2
                ),

                "quality": quality,

                "covered_seconds": round(
                    total_covered_seconds, 2
                ),
            },

            "demand": {

                "maximum": {
                    "value": (
                        self.rounded(
                            maximum_demand["value"]
                        )
                        if maximum_demand
                        else None
                    ),

                    "timestamp": (
                        maximum_demand[
                            "timestamp"
                        ].isoformat()
                        if maximum_demand
                        else None
                    ),
                },

                "minimum": {
                    "value": (
                        self.rounded(
                            minimum_demand["value"]
                        )
                        if minimum_demand
                        else None
                    ),

                    "timestamp": (
                        minimum_demand[
                            "timestamp"
                        ].isoformat()
                        if minimum_demand
                        else None
                    ),
                },

                "average": self.rounded(
                    average_demand
                ),

                "average_quality": average_demand_quality,

                "average_basis": "valid_recorded_duration",

                "coverage_percent": round(
                    coverage_percent, 2
                ),

                "unit": "kW",

                "valid_blocks": len(
                    valid_demands
                ),
            },

            "trend": trend,
        }
