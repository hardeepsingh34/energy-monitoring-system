import asyncio
import logging
import math
import time

from datetime import datetime, timezone

from app.services.alert_service import AlertService


logger = logging.getLogger(__name__)


class AlertEngine:

    def __init__(self, data_collector):

        self.data_collector = data_collector

        self.service = AlertService()

        self.rules = []

        self.states = {}

        self.active_alerts = {}

        self.live_values = {}

        self.running = False

        self.task = None

        self.last_cycle = None

        self.last_rule_refresh = 0

        self.rule_refresh_interval = 5

        self.max_sample_gap = 3.0

        self.last_error = None


    
    async def refresh_rules(self):

        new_rules = await self.service.get_rules()

        database_alerts = (
            await self.service.get_active_alerts()
        )

        previous = {
            rule["rule_id"]: rule
            for rule in self.rules
        }

        enabled_ids = {
            rule["rule_id"]
            for rule in new_rules
        }

        new_active_alerts = {
            alert["rule_id"]: alert
            for alert in database_alerts
        }

        for rule in new_rules:

            rule_id = rule["rule_id"]

            previous_alert = self.active_alerts.get(
                rule_id
            )

            current_alert = new_active_alerts.get(
                rule_id
            )

            previous_alert_id = (
                previous_alert["alert_id"]
                if previous_alert else None
            )

            current_alert_id = (
                current_alert["alert_id"]
                if current_alert else None
            )

            # Reset timers when configuration or
            # active alert identity changes.

            if (
                previous.get(rule_id) != rule
                or previous_alert_id != current_alert_id
            ):

                self.states.pop(
                    rule_id,
                    None,
                )

                self.live_values.pop(
                    rule_id,
                    None,
                )

        # Remove disabled or deleted rule states.

        self.states = {
            key: value

            for key, value in self.states.items()

            if key in enabled_ids
        }

        self.live_values = {
            key: value

            for key, value in self.live_values.items()

            if key in enabled_ids
        }

        # Synchronize active alerts with PostgreSQL.

        self.active_alerts = new_active_alerts

        self.rules = new_rules

        self.last_rule_refresh = time.monotonic()

        
    async def restore_active_alerts(self):

        alerts = await self.service.get_active_alerts()

        self.active_alerts = {
            alert["rule_id"]: alert
            for alert in alerts
        }

        self.live_values = {}

        print(
            f"Restored {len(alerts)} active alerts."
        )

    @staticmethod
    def is_valid_reading(meter, reading):

        value = reading.get("value")

        return (
            meter.get("status") == "online"
            and reading.get("quality") == "good"
            and isinstance(value, (int, float))
            and not isinstance(value, bool)
            and math.isfinite(value)
        )


    @staticmethod
    def is_triggered(rule, value):

        if rule["condition"] == "above":

            return value > rule["threshold"]

        if rule["condition"] == "below":

            return value < rule["threshold"]

        return False


    @staticmethod
    def is_recovered(rule, value):

        threshold = rule["threshold"]

        hysteresis = rule["hysteresis"]

        if rule["condition"] == "above":

            return value <= threshold - hysteresis

        if rule["condition"] == "below":

            return value >= threshold + hysteresis

        return False

    async def evaluate_rule(self, rule, meter):

        rule_id = rule["rule_id"]

        state = self.states.setdefault(
            rule_id,
            {
                "pending_since": None,
                "recovery_since": None,
                "last_sample": None
            }
        )

        now = time.monotonic()

        reading = (
            meter.get("readings") or {}
        ).get(rule["parameter"], {})

        if not self.is_valid_reading(meter, reading):

            state["pending_since"] = None

            state["recovery_since"] = None

            state["last_sample"] = None

            self.live_values.pop(rule_id, None)

            return

        value = reading["value"]

        unit = reading.get("unit", "")

        self.live_values[rule_id] = value

        previous_sample = state["last_sample"]

        if (
            previous_sample is not None
            and now - previous_sample > self.max_sample_gap
        ):

            state["pending_since"] = None

            state["recovery_since"] = None

        state["last_sample"] = now

        active_alert = self.active_alerts.get(rule_id)

        if active_alert:

            if self.is_recovered(rule, value):

                if state["recovery_since"] is None:

                    state["recovery_since"] = now

                elapsed = now - state["recovery_since"]

                if elapsed >= rule["recovery_delay"]:

                    cleared = await self.service.clear_alert(
                        active_alert["alert_id"],
                        value,
                        rule,
                    )

                    if not cleared:

                        self.states.pop(rule_id, None)

                        self.live_values.pop(rule_id, None)

                        self.last_rule_refresh = 0

                        return

                    if cleared:

                        self.active_alerts.pop(
                            rule_id, None
                        )

                        state["recovery_since"] = None

                        state["pending_since"] = None

                        print(
                            f"ALERT CLEARED | "
                            f'{rule["device_id"]} | '
                            f'{rule["rule_name"]}'
                        )

            else:

                state["recovery_since"] = None

            return

        if self.is_triggered(rule, value):

            if state["pending_since"] is None:

                state["pending_since"] = now

            elapsed = now - state["pending_since"]

            if elapsed >= rule["activation_delay"]:

                alert = await self.service.create_alert(
                    rule,
                    value,
                    unit,
                )

                if alert is None:

                    self.states.pop(
                        rule_id,
                        None,
                    )

                    self.live_values.pop(
                        rule_id,
                        None,
                    )

                    # Force rule refresh on the next loop.

                    self.last_rule_refresh = 0

                    return

                self.active_alerts[rule_id] = alert

                state["pending_since"] = None

                print(
                    f'{rule["severity"].upper()} ALERT | '
                    f'{rule["device_id"]} | '
                    f'{rule["rule_name"]} | '
                    f"{value:.3f} {unit}"
                )

        else:

            state["pending_since"] = None

    def invalidate_samples(self):

        self.live_values.clear()

        for state in self.states.values():

            state["pending_since"] = None

            state["recovery_since"] = None

            state["last_sample"] = None


    async def monitoring_loop(self):

        while self.running:

            try:

                now = time.monotonic()

                # Refresh rule configurations.

                if (
                    now - self.last_rule_refresh
                    >= self.rule_refresh_interval
                ):

                    await self.refresh_rules()

                snapshot = (
                    self.data_collector.get_latest_snapshot()
                )

                # No snapshot available.

                if not snapshot:

                    self.invalidate_samples()

                else:

                    timestamp = datetime.fromisoformat(
                        snapshot["timestamp"]
                    )

                    age = (
                        datetime.now(timezone.utc)
                        - timestamp
                    ).total_seconds()

                    # Reject stale or future-dated
                    # snapshots.

                    if (
                        age > self.max_sample_gap
                        or age < 0
                    ):

                        self.invalidate_samples()

                    elif (
                        snapshot["cycle_count"]
                        != self.last_cycle
                    ):

                        self.live_values.clear()

                        meters = {

                            meter["device_id"]: meter

                            for meter in snapshot.get(
                                "devices",
                                [],
                            )
                        }

                        for rule in self.rules:

                            meter = meters.get(
                                rule["device_id"]
                            )

                            if meter is not None:

                                await self.evaluate_rule(
                                    rule,
                                    meter,
                                )

                            else:

                                self.states.pop(
                                    rule["rule_id"],
                                    None,
                                )

                                self.live_values.pop(
                                    rule["rule_id"],
                                    None,
                                )

                        self.last_cycle = snapshot[
                            "cycle_count"
                        ]

                self.last_error = None

            except asyncio.CancelledError:

                raise

            except Exception as error:

                self.last_error = str(error)

                self.invalidate_samples()

                logger.exception(
                    "Alert engine error"
                )

                await asyncio.sleep(2)

            await asyncio.sleep(0.2)

    async def start(self):

        if self.running:
            return

        await self.refresh_rules()

        await self.restore_active_alerts()

        self.running = True

        self.task = asyncio.create_task(
            self.monitoring_loop()
        )

        print(
            f"Alert engine started | "
            f"{len(self.rules)} enabled rules"
        )

    async def stop(self):

        self.running = False

        if self.task:

            self.task.cancel()

            await asyncio.gather(
                self.task,
                return_exceptions=True
            )

            self.task = None

        print("Alert engine stopped.")

    async def get_active_alerts(self):

        alerts = await self.service.get_active_alerts()

        for alert in alerts:

            rule_id = alert["rule_id"]

            value = self.live_values.get(rule_id)

            alert["current_value"] = value

            alert["data_quality"] = (
                "good"
                if value is not None
                else "unavailable"
            )

        return alerts

    async def get_history(self, limit=500):

        return await self.service.get_history(limit)

    async def acknowledge_alert(
        self,
        alert_id: str,
        *,
        user_id: int,
        username: str,
    ):

        return await self.service.acknowledge_alert(
            alert_id,
            user_id=user_id,
            username=username,
        )

    async def get_summary(self):

        summary = await self.service.get_summary()

        return {
            **summary,

            "running": (
                self.running
                and self.task is not None
                and not self.task.done()
            ),

            "enabled_rules": len(self.rules),

            "last_error": self.last_error
        }