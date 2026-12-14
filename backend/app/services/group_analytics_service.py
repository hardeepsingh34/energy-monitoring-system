import math

from datetime import datetime
from zoneinfo import ZoneInfo

from fastapi import HTTPException

from sqlalchemy import select, text

from app.database import AsyncSessionLocal

from app.models.meter_hierarchy import (
    MeterHierarchy,
    MeterHierarchyNode,
)

from app.services.power_quality_service import (
    PowerQualityService,
)
from app.services.shift_resolver_service import (
    ShiftResolverService,
)


class GroupAnalyticsService:

    
    CONSUMPTION_QUERY = text("""
        WITH samples AS (

            SELECT
                device_id,
                timestamp,
                total_energy,
                status,
                quality

            FROM meter_readings

            WHERE device_id = ANY(
                CAST(:device_ids AS uuid[])
            )

            AND timestamp >=
                :start_time - INTERVAL '15 seconds'

            AND timestamp <= :end_time
        ),

        ordered AS (

            SELECT
                *,

                LAG(timestamp) OVER w
                    AS previous_time,

                LAG(total_energy) OVER w
                    AS previous_energy,

                LAG(status) OVER w
                    AS previous_status,

                LAG(quality ->> 'total_energy') OVER w
                    AS previous_quality

            FROM samples

            WINDOW w AS (
                PARTITION BY device_id
                ORDER BY timestamp
            )
        ),

        intervals AS (

            SELECT
                device_id,

                total_energy - previous_energy
                    AS energy_delta,

                EXTRACT(
                    EPOCH FROM timestamp - previous_time
                ) AS gap_seconds,

                EXTRACT(
                    EPOCH FROM
                    LEAST(timestamp, :end_time)
                    -
                    GREATEST(previous_time, :start_time)
                ) AS covered_seconds

            FROM ordered

            WHERE previous_time IS NOT NULL

                AND status = 'online'
                AND previous_status = 'online'

                AND quality ->> 'total_energy' = 'good'
                AND previous_quality = 'good'

                AND total_energy >= 0
                AND previous_energy >= 0

                AND total_energy < 'Infinity'::float8
                AND previous_energy < 'Infinity'::float8

                AND total_energy >= previous_energy

                AND timestamp > previous_time

                AND timestamp > :start_time

                AND EXTRACT(
                    EPOCH FROM timestamp - previous_time
                ) <= :max_gap
        )

        SELECT
            device_id,

            SUM(
                energy_delta
                * covered_seconds
                / NULLIF(gap_seconds, 0)
            ) AS consumption,

            SUM(covered_seconds)
                AS covered_seconds,

            COUNT(*) AS valid_intervals,

            COUNT(*) AS total_intervals

        FROM intervals

        WHERE covered_seconds > 0

        GROUP BY device_id
    """)

    def __init__(self):

            self.timezone = ZoneInfo("Asia/Kolkata")

            self.max_gap = 15

            self.minimum_coverage = 95.0

            self.power_quality = PowerQualityService()

            self.shift_resolver = ShiftResolverService()

            self.timezone = ZoneInfo("Asia/Kolkata")

            self.max_gap = 15

            self.minimum_coverage = 95.0

            self.power_quality = PowerQualityService()

            self.shift_resolver = ShiftResolverService()

    @staticmethod
    def safe_number(value):

        if value is None:
            return None

        try:
            value = float(value)

            if not math.isfinite(value):
                return None

            return value

        except (TypeError, ValueError):
            return None

    @staticmethod
    def rounded(value, digits=3):

        if value is None:
            return None

        return round(value, digits)

    async def get_hierarchy_nodes(
        self,
        hierarchy_id,
        root_node_id=None,
    ):

        async with AsyncSessionLocal() as session:

            hierarchy = await session.get(
                MeterHierarchy,
                hierarchy_id,
            )

            if hierarchy is None:
                raise HTTPException(
                    status_code=404,
                    detail="Hierarchy not found",
                )

            statement = (
                select(MeterHierarchyNode)
                .where(
                    MeterHierarchyNode.hierarchy_id
                    == hierarchy_id
                )
                .order_by(
                    MeterHierarchyNode.display_order
                )
            )

            result = await session.execute(statement)

            nodes = result.scalars().all()

            if not nodes:
                raise HTTPException(
                    status_code=404,
                    detail="Hierarchy has no meters",
                )

            if root_node_id is not None:

                root = next(
                    (
                        node for node in nodes
                        if node.node_id == root_node_id
                    ),
                    None,
                )

            else:

                root = next(
                    (
                        node for node in nodes
                        if node.parent_id is None
                    ),
                    None,
                )

            if root is None:
                raise HTTPException(
                    status_code=404,
                    detail="Selected root node not found",
                )

            children = [
                node for node in nodes
                if node.parent_id == root.node_id
            ]

            return root, children

    
    async def get_period_consumption(
        self,
        device_ids,
        start_time,
        end_time,
    ):

        if not device_ids:
            return {}

        if (
            start_time.tzinfo is None
            or end_time.tzinfo is None
        ):
            raise HTTPException(
                status_code=400,
                detail="Timezone-aware timestamps required",
            )

        elapsed_seconds = (
            end_time - start_time
        ).total_seconds()

        if elapsed_seconds <= 0:
            return {}

        if end_time > datetime.now(self.timezone):

            raise HTTPException(
                status_code=400,
                detail="Period cannot end in the future",
            )

        if elapsed_seconds > 31 * 86400:

            raise HTTPException(
                status_code=400,
                detail="Maximum period is 31 days",
            )

        async with AsyncSessionLocal() as session:

            result = await session.execute(
                self.CONSUMPTION_QUERY,
                {
                    "device_ids": [
                        str(device_id)
                        for device_id in device_ids
                    ],

                    "start_time": start_time,

                    "end_time": end_time,

                    "max_gap": self.max_gap,
                },
            )

            rows = result.mappings().all()

        consumption = {}

        for row in rows:

            value = self.safe_number(
                row["consumption"]
            )

            covered_seconds = self.safe_number(
                row["covered_seconds"]
            ) or 0

            coverage = min(
                100,
                covered_seconds / elapsed_seconds * 100,
            )

            if value is None or covered_seconds <= 0:

                quality = "unavailable"

            elif coverage < self.minimum_coverage:

                quality = "partial"

            else:

                quality = "good"

            consumption[str(row["device_id"])] = {

                "value": self.rounded(value),

                "unit": "kWh",

                "coverage_percent": round(
                    coverage, 2
                ),

                "covered_seconds": round(
                    covered_seconds, 2
                ),

                "quality": quality,

                "valid_intervals": (
                    row["valid_intervals"]
                ),

                "total_intervals": (
                    row["total_intervals"]
                ),
            }

        return consumption


    async def get_today_consumption(
        self,
        device_ids,
    ):

        now = datetime.now(self.timezone)

        start_time = now.replace(
            hour=0,
            minute=0,
            second=0,
            microsecond=0,
        )

        return await self.get_period_consumption(
            device_ids=device_ids,
            start_time=start_time,
            end_time=now,
        )


    def get_live_power(self, meter):

        if not meter:
            return None

        if not self.power_quality.is_fresh(meter):
            return None

        return self.safe_number(
            self.power_quality.get_value(
                meter,
                "active_power",
            )
        )

    async def get_summary(
        self,
        hierarchy_id,
        root_node_id,
        meters,
        top_limit=10,
    ):

        root, children = await self.get_hierarchy_nodes(
            hierarchy_id,
            root_node_id,
        )

        live_map = {
            str(meter["database_device_id"]): meter

            for meter in meters

            if meter.get("database_device_id")
        }

        root_meter = live_map.get(
            str(root.device_id)
        )

        main_power = self.get_live_power(
            root_meter
        )

        device_ids = [
            root.device_id,
            *[
                child.device_id
                for child in children
            ],
        ]

        consumption = await self.get_today_consumption(
            device_ids
        )

        unavailable = {
            "value": None,
            "unit": "kWh",
            "coverage_percent": 0,
            "quality": "unavailable",
            "valid_intervals": 0,
            "total_intervals": 0,
        }

        groups = []

        for child in children:

            device_id = str(child.device_id)

            meter = live_map.get(device_id)

            power = self.get_live_power(meter)

            energy = consumption.get(
                device_id,
                unavailable,
            )

            load_share = None

            if (
                main_power is not None
                and main_power > 0
                and power is not None
            ):

                load_share = (
                    power / main_power
                ) * 100

            groups.append({
                "node_id": str(child.node_id),
                "device_id": device_id,
                "group_name": child.node_name,

                "status": (
                    meter.get("status", "unknown")
                    if meter
                    else "unavailable"
                ),

                "active_power": self.rounded(power),

                "load_share_percent":
                    self.rounded(load_share, 2),

                "consumption_today": energy["value"],

                "consumption_quality": energy["quality"],

                "coverage_percent":
                    energy["coverage_percent"],
            })

        valid_loads = [
            group["active_power"]
            for group in groups
            if group["active_power"] is not None
        ]

        group_load = (
            sum(valid_loads)
            if valid_loads
            else None
        )

        complete = (
            bool(groups)
            and len(valid_loads) == len(groups)
        )

        unaccounted_power = None

        if (
            complete
            and main_power is not None
            and group_load is not None
        ):

            unaccounted_power = (
                main_power - group_load
            )

        main_energy = consumption.get(
            str(root.device_id),
            unavailable,
        )

        # Rank only groups with sufficient
        # historical data coverage.

        top_consumers = [
            dict(group)
            for group in groups
            if (
                group["consumption_today"] is not None
                and group["consumption_quality"] in (
                    "good",
                    "partial",
                )
            )
        ]

        top_consumers.sort(
            key=lambda group: group["consumption_today"],
            reverse=True,
        )

        top_consumers = top_consumers[:top_limit]

        for rank, group in enumerate(
            top_consumers,
            start=1,
        ):

            group["rank"] = rank

            group["energy_share_percent"] = None

            if (
                main_energy["quality"] == "good"
                and main_energy["value"] is not None
                and main_energy["value"] > 0
            ):

                group["energy_share_percent"] = round(
                    group["consumption_today"]
                    / main_energy["value"]
                    * 100,
                    2,
                )

        return {
            "hierarchy_id": str(hierarchy_id),

            "root_node_id": str(root.node_id),

            "main_meter_id": str(root.device_id),

            "main_meter_name": root.node_name,

            "timestamp": datetime.now(
                self.timezone
            ).isoformat(),

            "main_power": self.rounded(main_power),

            "total_group_load": self.rounded(group_load),

            "unaccounted_power":
                self.rounded(unaccounted_power),

            "total_groups": len(groups),

            "available_groups": len(valid_loads),

            "load_quality": (
                "good" if complete
                else "partial" if valid_loads
                else "unavailable"
            ),

            "main_consumption_today": main_energy,

            "groups": groups,

            "top_consumers": top_consumers,
        }

    
    async def get_shift_summary(
        self,
        hierarchy_id,
        root_node_id,
        shift_id,
        shift_date,
        top_limit=10,
    ):

        shift = await self.shift_resolver.get_selected_shift(
            shift_id,
            shift_date,
        )

        if not shift or shift["status"] == "upcoming":

            raise HTTPException(
                status_code=400,
                detail="Shift has not started",
            )

        start_time = datetime.fromisoformat(
            shift["calculation_start"]
        )

        end_time = datetime.fromisoformat(
            shift["calculation_end"]
        )

        root, children = await self.get_hierarchy_nodes(
            hierarchy_id,
            root_node_id,
        )

        device_ids = [
            root.device_id,
            *[
                child.device_id
                for child in children
            ],
        ]

        consumption = await self.get_period_consumption(
            device_ids=device_ids,
            start_time=start_time,
            end_time=end_time,
        )

        unavailable = {
            "value": None,
            "unit": "kWh",
            "coverage_percent": 0,
            "covered_seconds": 0,
            "quality": "unavailable",
            "valid_intervals": 0,
            "total_intervals": 0,
        }

        main_energy = consumption.get(
            str(root.device_id),
            unavailable,
        )

        main_value = main_energy["value"]

        groups = []

        for child in children:

            device_id = str(child.device_id)

            energy = consumption.get(
                device_id,
                unavailable,
            )

            value = energy["value"]

            energy_share = None

            if (
                main_value is not None
                and main_value > 0
                and value is not None
                and main_energy["quality"] == "good"
                and energy["quality"] == "good"
            ):

                energy_share = (
                    value / main_value * 100
                )

            groups.append({

                "node_id": str(child.node_id),

                "device_id": device_id,

                "group_name": child.node_name,

                "consumption_kwh": value,

                "consumption_quality": energy["quality"],

                "coverage_percent": (
                    energy["coverage_percent"]
                ),

                "covered_seconds": (
                    energy["covered_seconds"]
                ),

                "energy_share_percent": self.rounded(
                    energy_share, 2
                ),

                "is_provisional": (
                    energy["quality"] == "partial"
                    or shift["status"] == "active"
                ),
            })

        valid_groups = [
            group
            for group in groups
            if group["consumption_kwh"] is not None
        ]

        good_groups = [
            group
            for group in valid_groups
            if group["consumption_quality"] == "good"
        ]

        total_group_energy = (
            sum(
                group["consumption_kwh"]
                for group in valid_groups
            )
            if valid_groups
            else None
        )

        complete = (
            bool(groups)
            and len(good_groups) == len(groups)
        )

        unaccounted_energy = None

        if (
            complete
            and main_energy["quality"] == "good"
            and main_value is not None
            and total_group_energy is not None
        ):

            unaccounted_energy = (
                main_value - total_group_energy
            )

        top_consumers = [
            dict(group)
            for group in valid_groups
        ]

        top_consumers.sort(
            key=lambda group: group["consumption_kwh"],
            reverse=True,
        )

        top_consumers = top_consumers[:top_limit]

        for rank, group in enumerate(
            top_consumers,
            start=1,
        ):

            group["rank"] = rank

        group_quality = (
            "good"
            if complete
            else "partial"
            if valid_groups
            else "unavailable"
        )

        return {

            "hierarchy_id": str(hierarchy_id),

            "root_node_id": str(root.node_id),

            "main_meter_id": str(root.device_id),

            "main_meter_name": root.node_name,

            "shift": shift,

            "start_at": start_time.isoformat(),

            "end_at": end_time.isoformat(),

            "timestamp": datetime.now(
                self.timezone
            ).isoformat(),

            "main_consumption": main_energy,

            "total_group_consumption_kwh": self.rounded(
                total_group_energy
            ),

            "unaccounted_energy_kwh": self.rounded(
                unaccounted_energy
            ),

            "total_groups": len(groups),

            "available_groups": len(valid_groups),

            "good_quality_groups": len(good_groups),

            "group_quality": group_quality,

            "ranking_basis": "recorded_energy",

            "ranking_provisional": (
                not complete
                or shift["status"] == "active"
            ),

            "groups": groups,

            "top_consumers": top_consumers,
        }
