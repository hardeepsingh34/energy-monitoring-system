from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from sqlalchemy import text

from app.database import AsyncSessionLocal


class MasterDashboardService:

    QUERY = text("""
        WITH readings AS (
            SELECT
                id,
                timestamp,
                CASE
                    WHEN status = 'online'
                    AND quality ->> 'total_energy' = 'good'
                    THEN total_energy
                END AS energy

            FROM meter_readings

            WHERE device_id = :device_id
            AND timestamp >= :start_time
            AND timestamp <= :end_time
        ),

        previous AS (
            SELECT
                timestamp,
                energy,

                LAG(timestamp) OVER (
                    ORDER BY timestamp, id
                ) AS previous_timestamp,

                LAG(energy) OVER (
                    ORDER BY timestamp, id
                ) AS previous_energy

            FROM readings
        ),

        differences AS (
            SELECT
                timestamp,
                previous_timestamp,

                energy - previous_energy AS delta,

                EXTRACT(
                    EPOCH FROM
                    timestamp - previous_timestamp
                ) AS seconds

            FROM previous
        ),

        valid AS (
            SELECT *
            FROM differences
            WHERE seconds > 0
            AND seconds <= :max_gap
            AND delta >= 0
            AND delta < 'Infinity'::float8
        ),

        blocks AS (
            SELECT
                date_bin(
                    INTERVAL '15 minutes',
                    timestamp,
                    CAST(:origin AS timestamptz)
                ) AS block_start,

                SUM(delta) AS energy,

                SUM(seconds) AS coverage_seconds

            FROM valid

            WHERE previous_timestamp >= date_bin(
                INTERVAL '15 minutes',
                timestamp,
                CAST(:origin AS timestamptz)
            )

            GROUP BY block_start
        )

        SELECT
            block_start,
            energy,
            coverage_seconds

        FROM blocks
        ORDER BY block_start
    """)

    def __init__(self):

        self.timezone = ZoneInfo("Asia/Kolkata")
        self.max_gap = 15

    async def get_summary(
        self,
        device_id,
        contract_demand=None
    ):

        now = datetime.now(self.timezone)

        today = now.replace(
            hour=0,
            minute=0,
            second=0,
            microsecond=0
        )

        yesterday = today - timedelta(days=1)

        this_hour = now.replace(
            minute=0,
            second=0,
            microsecond=0
        )

        last_hour = this_hour - timedelta(hours=1)

        this_month = today.replace(day=1)

        last_month = (
            this_month - timedelta(days=1)
        ).replace(day=1)

        current_block = now.replace(
            minute=(now.minute // 15) * 15,
            second=0,
            microsecond=0
        )

        async with AsyncSessionLocal() as session:

            result = await session.execute(
                self.QUERY,
                {
                    "device_id": device_id,
                    "start_time": last_month,
                    "end_time": now,
                    "max_gap": self.max_gap,
                    "origin": today
                }
            )

            rows = result.mappings().all()

        blocks = [
            {
                "timestamp": row["block_start"],
                "energy": float(row["energy"]),
                "seconds": float(
                    row["coverage_seconds"]
                )
            }
            for row in rows
        ]

        def consumption(start, end):

            selected = [
                block for block in blocks
                if start <= block["timestamp"] < end
            ]

            expected_seconds = (
                end - start
            ).total_seconds()

            covered_seconds = sum(
                block["seconds"]
                for block in selected
            )

            coverage = (
                min(
                    100,
                    covered_seconds
                    / expected_seconds * 100
                )
                if expected_seconds > 0
                else 0
            )

            return {
                "value": round(
                    sum(
                        block["energy"]
                        for block in selected
                    ), 3
                ) if selected else None,

                "coverage": round(coverage, 2),

                "quality": (
                    "unavailable"
                    if not selected
                    else "partial"
                    if coverage < 95
                    else "good"
                )
            }

        def maximum_demand(start, end):

            valid_blocks = [
                block for block in blocks
                if start <= block["timestamp"]
                and block["timestamp"]
                + timedelta(minutes=15) <= end
                and block["seconds"] >= 855
            ]

            if not valid_blocks:
                return {
                    "value": None,
                    "timestamp": None
                }

            peak = max(
                valid_blocks,
                key=lambda block: block["energy"]
            )

            return {
                "value": round(
                    peak["energy"] * 4, 3
                ),
                "timestamp": peak[
                    "timestamp"
                ].isoformat()
            }

        md_today = maximum_demand(today, now)

        md_month = maximum_demand(
            this_month, now
        )

        current = next(
            (
                block for block in blocks
                if block["timestamp"] == current_block
            ),
            None
        )

        elapsed = (
            now - current_block
        ).total_seconds()

        current_demand = None

        if (
            current
            and elapsed >= 30
            and current["seconds"] >= elapsed * 0.95
        ):
            current_demand = round(
                current["energy"] * 3600 / elapsed,
                3
            )

        last_block = maximum_demand(
            current_block - timedelta(minutes=15),
            current_block
        )

        utilization = None

        if (
            contract_demand is not None
            and contract_demand > 0
            and md_month["value"] is not None
        ):
            utilization = round(
                md_month["value"]
                / contract_demand * 100,
                2
            )

        return {
            "device_id": str(device_id),
            "timestamp": now.isoformat(),

            "consumption": {
                "today": consumption(today, now),

                "yesterday": consumption(
                    yesterday, today
                ),

                "this_hour": consumption(
                    this_hour, now
                ),

                "last_hour": consumption(
                    last_hour, this_hour
                ),

                "this_month": consumption(
                    this_month, now
                ),

                "last_month": consumption(
                    last_month, this_month
                )
            },

            "demand": {
                "current_demand": current_demand,
                "last_block": last_block["value"],
                "md_today": md_today,
                "md_this_month": md_month,
                "contract_demand": contract_demand,
                "md_vs_contract": utilization
            }
        }