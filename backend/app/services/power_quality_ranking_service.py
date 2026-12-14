import math

from datetime import datetime, timezone

from app.power_quality_thresholds import (
    POWER_QUALITY_THRESHOLDS,
)

from app.services.power_quality_service import (
    PowerQualityService,
)


class PowerQualityRankingService:

    SEVERITY_ORDER = {
        "critical": 4,
        "warning": 3,
        "normal": 2,
        "unknown": 1,
        "unavailable": 0,
    }

    def __init__(self):

        self.thresholds = POWER_QUALITY_THRESHOLDS

        self.power_quality = PowerQualityService()

    @staticmethod
    def safe_number(value):

        if value is None or isinstance(value, bool):
            return None

        try:

            value = float(value)

            if not math.isfinite(value):
                return None

            return value

        except (ValueError, TypeError):
            return None

    def evaluate_parameter(
        self,
        parameter,
        value,
    ):

        config = self.thresholds[parameter]

        value = self.safe_number(value)

        result = {
            "parameter": parameter,
            "label": config["label"],
            "value": value,
            "unit": config["unit"],
            "warning_threshold": config["warning"],
            "critical_threshold": config["critical"],
            "weight": config["weight"],
            "status": "unknown",
            "score": None,
        }

        if value is None:
            return result

        if value < 0:
            return result

        if parameter == "power_factor" and value > 1:
            return result

        warning = config["warning"]

        critical = config["critical"]

        # Works for both increasing and
        # decreasing severity thresholds.

        ratio = (
            (value - warning)
            / (critical - warning)
        )

        if ratio >= 1:

            status = "critical"

            score = 100.0

        elif ratio >= 0:

            status = "warning"

            score = 25.0 + (75.0 * ratio)

        else:

            status = "normal"

            score = 0.0

        result["status"] = status

        result["score"] = round(score, 3)

        return result

    def evaluate_meter(self, meter):

        quality = (
            self.power_quality.calculate_meter_quality(
                meter
            )
        )

        result = {
            "device_id": meter.get("device_id"),

            "database_device_id":
                meter.get("database_device_id"),

            "device_name":
                meter.get("device_name"),

            "ip_address":
                meter.get("ip_address"),

            "port":
                meter.get("port"),

            "status":
                quality.get("status"),

            "active_power":
                quality.get("active_power"),

            "power_factor":
                quality.get("power_factor"),

            "voltage_thd":
                quality.get("voltage_thd"),

            "current_thd":
                quality.get("current_thd"),

            "voltage_unbalance":
                quality.get("voltage_unbalance"),

            "current_unbalance":
                quality.get("current_unbalance"),

            "severity": "unavailable",

            "severity_score": None,

            "data_coverage_percent": 0,

            "warning_count": 0,

            "critical_count": 0,

            "unknown_count": len(self.thresholds),

            "issues": [],

            "parameters": {},
        }

        if not self.power_quality.is_fresh(meter):
            return result

        evaluations = {}

        for parameter in self.thresholds:

            evaluations[parameter] = (
                self.evaluate_parameter(
                    parameter,
                    quality.get(parameter),
                )
            )

        result["parameters"] = evaluations

        valid = [
            item
            for item in evaluations.values()
            if item["score"] is not None
        ]

        warnings = [
            item
            for item in valid
            if item["status"] == "warning"
        ]

        critical = [
            item
            for item in valid
            if item["status"] == "critical"
        ]

        unknown_count = (
            len(self.thresholds) - len(valid)
        )

        result["warning_count"] = len(warnings)

        result["critical_count"] = len(critical)

        result["unknown_count"] = unknown_count

        result["data_coverage_percent"] = round(
            len(valid)
            / len(self.thresholds)
            * 100,
            2,
        )

        if not valid:

            result["severity"] = "unknown"

            return result

        weighted_score = sum(
            item["score"] * item["weight"]
            for item in valid
        )

        available_weight = sum(
            item["weight"]
            for item in valid
        )

        result["severity_score"] = round(
            weighted_score / available_weight,
            2,
        )

        if critical:

            result["severity"] = "critical"

        elif warnings:

            result["severity"] = "warning"

        elif unknown_count > 0:

            # Do not declare a meter normal
            # when some readings are missing.

            result["severity"] = "unknown"

        else:

            result["severity"] = "normal"

        issues = critical + warnings

        issues.sort(
            key=lambda item: item["score"],
            reverse=True,
        )

        result["issues"] = [
            {
                "parameter": item["parameter"],
                "label": item["label"],
                "value": item["value"],
                "unit": item["unit"],
                "status": item["status"],
            }
            for item in issues
        ]

        return result

    def get_ranking(
        self,
        meters,
        meter_ids=None,
        limit=10,
        include_normal=True,
        include_unavailable=False,
    ):

        if meter_ids is not None:

            selected = set(meter_ids)

            meters = [
                meter
                for meter in meters
                if (
                    meter.get("device_id") in selected

                    or str(
                        meter.get("database_device_id")
                    ) in selected
                )
            ]

        evaluated = [
            self.evaluate_meter(meter)
            for meter in meters
        ]

        counts = {
            "normal": 0,
            "warning": 0,
            "critical": 0,
            "unknown": 0,
            "unavailable": 0,
        }

        for meter in evaluated:

            counts[meter["severity"]] += 1

        ranked = []

        for meter in evaluated:

            if (
                not include_normal
                and meter["severity"] == "normal"
            ):
                continue

            if (
                not include_unavailable
                and meter["severity"] == "unavailable"
            ):
                continue

            ranked.append(meter)

        ranked.sort(
            key=lambda meter: (
                -self.SEVERITY_ORDER[
                    meter["severity"]
                ],

                -(meter["severity_score"] or 0),

                -meter["critical_count"],

                -meter["warning_count"],

                str(meter["device_id"]),
            )
        )

        ranked = ranked[:limit]

        for rank, meter in enumerate(
            ranked,
            start=1,
        ):

            meter["rank"] = rank

        return {
            "timestamp": datetime.now(
                timezone.utc
            ).isoformat(),

            "total_meters": len(evaluated),

            "normal_meters": counts["normal"],

            "warning_meters": counts["warning"],

            "critical_meters": counts["critical"],

            "unknown_meters": counts["unknown"],

            "unavailable_meters":
                counts["unavailable"],

            "returned_meters": len(ranked),

            "thresholds": self.thresholds,

            "watchlist": ranked,
        }