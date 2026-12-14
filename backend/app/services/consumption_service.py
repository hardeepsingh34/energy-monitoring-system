
from sqlalchemy import text

from app.database import AsyncSessionLocal


class ConsumptionService:

    PARAMETERS = {
        "total_energy": "kWh",
        "apparent_energy": "kVAh"
    }

    INTERVALS = {
        "hour": "hour",
        "day": "day",
        "week": "week",
        "month": "month",
        "year": "year"
    }

    QUERY = text("""
        WITH readings AS (

            SELECT
                id,
                timestamp,

                CASE
                    WHEN status = 'online'
                    AND quality ->> 'total_energy' = 'good'
                    THEN total_energy
                    ELSE NULL
                END AS kwh,

                CASE
                    WHEN status = 'online'
                    AND extra_parameters
                        -> 'apparent_energy'
                        ->> 'quality' = 'good'
                    THEN CAST(
                        extra_parameters
                        -> 'apparent_energy'
                        ->> 'value'
                        AS DOUBLE PRECISION
                    )
                    ELSE NULL
                END AS kvah

            FROM meter_readings

            WHERE device_id = :device_id
              AND timestamp >= :start_time
              AND timestamp < :end_time

        ),

        previous_readings AS (

            SELECT
                timestamp,
                kwh,
                kvah,

                LAG(timestamp) OVER (
                    ORDER BY timestamp, id
                ) AS previous_timestamp,

                LAG(kwh) OVER (
                    ORDER BY timestamp, id
                ) AS previous_kwh,

                LAG(kvah) OVER (
                    ORDER BY timestamp, id
                ) AS previous_kvah

            FROM readings

        ),

        differences AS (

            SELECT
                timestamp,

                EXTRACT(
                    EPOCH FROM
                    timestamp - previous_timestamp
                ) AS gap_seconds,

                kwh - previous_kwh AS kwh_difference,

                kvah - previous_kvah AS kvah_difference

            FROM previous_readings

            WHERE previous_timestamp IS NOT NULL

        ),

        bucketed AS (

            SELECT

                DATE_TRUNC(
                    :interval,
                    TIMEZONE(:timezone, timestamp)
                ) AS bucket,

                gap_seconds,

                kwh_difference,

                kvah_difference

            FROM differences

        )

        SELECT

            bucket,

            SUM(
                CASE
                    WHEN gap_seconds > 0
                    AND gap_seconds <= :max_gap_seconds
                    AND kwh_difference >= 0
                    THEN kwh_difference
                    ELSE NULL
                END
            ) AS active_consumption,

            SUM(
                CASE
                    WHEN gap_seconds > 0
                    AND gap_seconds <= :max_gap_seconds
                    AND kvah_difference >= 0
                    THEN kvah_difference
                    ELSE NULL
                END
            ) AS apparent_consumption,

            COUNT(*) FILTER (
                WHERE kwh_difference < 0
            ) AS active_counter_decreases,

            COUNT(*) FILTER (
                WHERE kvah_difference < 0
            ) AS apparent_counter_decreases,

            COUNT(*) FILTER (
                WHERE gap_seconds > :max_gap_seconds
            ) AS communication_gaps,

            COUNT(*) FILTER (
                WHERE gap_seconds > 0
                AND gap_seconds <= :max_gap_seconds
                AND kwh_difference >= 0
            ) AS valid_active_intervals,

            COUNT(*) FILTER (
                WHERE gap_seconds > 0
                AND gap_seconds <= :max_gap_seconds
                AND kvah_difference >= 0
            ) AS valid_apparent_intervals,

            COUNT(*) AS total_intervals

        FROM bucketed

        GROUP BY bucket

        ORDER BY bucket
    """)

    def __init__(self, max_gap_seconds=15):

        self.max_gap_seconds = max_gap_seconds

    def format_value(self, value):

        if value is None:
            return None

        return round(float(value), 6)

    async def get_consumption_trends(
        self,
        device_id,
        start_time,
        end_time,
        interval="hour",
        timezone="Asia/Kolkata"
    ):

        if interval not in self.INTERVALS:

            raise ValueError(
                "Unsupported consumption interval"
            )

        async with AsyncSessionLocal() as session:

            result = await session.execute(
                self.QUERY,
                {
                    "device_id": device_id,
                    "start_time": start_time,
                    "end_time": end_time,
                    "interval": self.INTERVALS[interval],
                    "timezone": timezone,
                    "max_gap_seconds": self.max_gap_seconds
                }
            )

            rows = result.mappings().all()

        points = []

        for row in rows:

            points.append({

                "timestamp": row["bucket"].isoformat(),

                "active_energy": {
                    "consumption": self.format_value(
                        row["active_consumption"]
                    ),
                    "unit": "kWh",
                    "valid_intervals": row[
                        "valid_active_intervals"
                    ],
                    "counter_decreases": row[
                        "active_counter_decreases"
                    ]
                },

                "apparent_energy": {
                    "consumption": self.format_value(
                        row["apparent_consumption"]
                    ),
                    "unit": "kVAh",
                    "valid_intervals": row[
                        "valid_apparent_intervals"
                    ],
                    "counter_decreases": row[
                        "apparent_counter_decreases"
                    ]
                },

                "communication_gaps": row[
                    "communication_gaps"
                ],

                "total_intervals": row[
                    "total_intervals"
                ]
            })

        return {
            "device_id": str(device_id),
            "start_time": start_time.isoformat(),
            "end_time": end_time.isoformat(),
            "timezone": timezone,
            "interval": interval,
            "max_gap_seconds": self.max_gap_seconds,
            "total_points": len(points),
            "points": points
        }

    async def get_consumption(
        self,
        device_id,
        start_time,
        end_time,
        timezone="Asia/Kolkata"
    ):

        data = await self.get_consumption_trends(
            device_id=device_id,
            start_time=start_time,
            end_time=end_time,
            interval="day",
            timezone=timezone
        )

        points = data["points"]

        total_intervals = sum(
            point["total_intervals"]
            for point in points
        )

        communication_gaps = sum(
            point["communication_gaps"]
            for point in points
        )

        def summarize(parameter, unit):

            values = [
                point[parameter]["consumption"]
                for point in points
                if point[parameter]["consumption"]
                is not None
            ]

            valid_intervals = sum(
                point[parameter]["valid_intervals"]
                for point in points
            )

            decreases = sum(
                point[parameter]["counter_decreases"]
                for point in points
            )

            coverage = (
                valid_intervals / total_intervals * 100
                if total_intervals > 0
                else 0
            )

            return {
                "consumption": (
                    round(sum(values), 6)
                    if values
                    else None
                ),
                "unit": unit,
                "valid_intervals": valid_intervals,
                "counter_decreases": decreases,
                "interval_coverage_percent": round(
                    coverage, 2
                ),
                "quality": (
                    "unavailable"
                    if not values
                    else "partial"
                    if valid_intervals < total_intervals
                    else "good"
                )
            }

        return {
            "device_id": str(device_id),
            "start_time": start_time.isoformat(),
            "end_time": end_time.isoformat(),
            "timezone": timezone,

            "active_energy": summarize(
                "active_energy", "kWh"
            ),

            "apparent_energy": summarize(
                "apparent_energy", "kVAh"
            ),

            "total_intervals": total_intervals,
            "communication_gaps": communication_gaps
        }
