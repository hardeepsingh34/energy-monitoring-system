import math

from datetime import datetime, timezone


class PowerQualityService:

    def __init__(self, max_age_seconds=10):

        self.max_age_seconds = max_age_seconds

    def is_fresh(self, meter):

        if not meter:
            return False

        if meter.get("status") != "online":
            return False

        try:
            timestamp = datetime.fromisoformat(
                meter["last_success"].replace(
                    "Z", "+00:00"
                )
            )

            age = (
                datetime.now(timezone.utc) - timestamp
            ).total_seconds()

            return -2 <= age <= self.max_age_seconds

        except (ValueError, TypeError, KeyError):
            return False

    def get_value(self, meter, parameter):

        if not self.is_fresh(meter):
            return None

        reading = meter.get(
            "parameters", {}
        ).get(parameter, {})

        if reading.get("quality") != "good":
            return None

        value = reading.get("value")

        if isinstance(value, bool):
            return None

        if not isinstance(value, (int, float)):
            return None

        if not math.isfinite(value):
            return None

        return float(value)

    def average(self, values):

        valid = [
            value for value in values
            if value is not None
        ]

        if not valid:
            return None

        return round(sum(valid) / len(valid), 3)

    def calculate_unbalance(self, values):

        if len(values) != 3:
            return None

        if any(
            value is None or value < 0
            for value in values
        ):
            return None

        average = sum(values) / 3

        if average <= 0:
            return None

        maximum_deviation = max(
            abs(value - average)
            for value in values
        )

        return round(
            maximum_deviation / average * 100,
            3
        )

    def get_power_factor(self, meter):

        value = self.get_value(
            meter, "power_factor"
        )

        if value is None or abs(value) > 1:
            return None

        return value

    def get_thd(self, meter, parameter):

        value = self.get_value(
            meter, parameter
        )

        if value is None or value < 0:
            return None

        return value

    def calculate_meter_quality(self, meter):

        voltage_values = [
            self.get_value(meter, "voltage_l12"),
            self.get_value(meter, "voltage_l23"),
            self.get_value(meter, "voltage_l31")
        ]

        current_values = [
            self.get_value(meter, "current_l1"),
            self.get_value(meter, "current_l2"),
            self.get_value(meter, "current_l3")
        ]

        return {
            "device_id": meter["device_id"],

            "database_device_id": meter.get(
                "database_device_id"
            ),

            "device_name": meter.get(
                "device_name"
            ),

            "status": (
                "online"
                if self.is_fresh(meter)
                else "unavailable"
            ),

            "active_power": self.get_value(
                meter, "active_power"
            ),

            "power_factor": self.get_power_factor(
                meter
            ),

            "voltage_thd": self.get_thd(
                meter, "voltage_thd_avg"
            ),

            "current_thd": self.get_thd(
                meter, "current_thd_avg"
            ),

            "voltage_unbalance":
                self.calculate_unbalance(
                    voltage_values
                ),

            "current_unbalance":
                self.calculate_unbalance(
                    current_values
                )
        }

    def get_summary(
        self,
        meters,
        main_meter_id,
        meter_ids
    ):

        selected_ids = set(meter_ids)

        selected_ids.add(main_meter_id)

        selected_meters = [
            meter for meter in meters
            if meter["device_id"] in selected_ids
        ]

        readings = [
            self.calculate_meter_quality(meter)
            for meter in selected_meters
        ]

        online = [
            meter for meter in readings
            if meter["status"] == "online"
        ]

        main_meter = next(
            (
                meter for meter in readings
                if meter["device_id"] == main_meter_id
            ),
            {}
        )

        power_factors = [
            abs(meter["power_factor"])
            for meter in online
            if meter["power_factor"] is not None
        ]

        # Arithmetic mean of PF magnitudes.
        # This is not aggregate electrical PF.

        average_pf = self.average(power_factors)

        lowest_pf = (
            min(power_factors)
            if power_factors
            else None
        )

        return {
            "main_meter_id": main_meter_id,

            "plant_load": main_meter.get(
                "active_power"
            ),

            "main_meter_pf": main_meter.get(
                "power_factor"
            ),

            "average_pf": average_pf,

            "lowest_pf": lowest_pf,

            "voltage_thd": self.average([
                meter["voltage_thd"]
                for meter in online
            ]),

            "current_thd": self.average([
                meter["current_thd"]
                for meter in online
            ]),

            "voltage_unbalance": self.average([
                meter["voltage_unbalance"]
                for meter in online
            ]),

            "current_unbalance": self.average([
                meter["current_unbalance"]
                for meter in online
            ]),

            "total_meters": len(readings),

            "online_meters": len(online),

            "valid_pf_meters": len(power_factors),

            "watchlist": readings
        }