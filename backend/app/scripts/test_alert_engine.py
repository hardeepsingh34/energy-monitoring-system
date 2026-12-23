
import unittest

from unittest.mock import AsyncMock, patch

from app.services.alert_engine import AlertEngine


# ==========================================
# MOCK DATA COLLECTOR
# ==========================================

class MockDataCollector:

    def get_latest_snapshot(self):

        return None


# ==========================================
# ALERT ENGINE TESTS
# ==========================================

class TestAlertEngine(
    unittest.IsolatedAsyncioTestCase
):

    def setUp(self):

        self.engine = AlertEngine(
            MockDataCollector()
        )

        self.engine.service = AsyncMock()

        self.rule = {

            "rule_id": "test-rule-001",

            "database_device_id": "test-device",

            "device_id": "127.0.0.1:1502:1",

            "rule_name": "High Voltage Test",

            "parameter": "voltage_l1",

            "condition": "above",

            "threshold": 253.0,

            "severity": "critical",

            "activation_delay": 5.0,

            "recovery_delay": 5.0,

            "hysteresis": 3.0,

            "updated_at": "revision-1",
        }

        self.alert = {

            "alert_id": "test-alert-001",

            "rule_id": self.rule["rule_id"],

            "status": "active",
        }

        self.engine.service.create_alert.return_value = (
            self.alert.copy()
        )

        self.engine.service.clear_alert.return_value = (
            True
        )

        self.engine.service.get_rules.return_value = [
            self.rule.copy()
        ]

        self.engine.service.get_active_alerts.return_value = []

        self.clock = 100.0

        # Control time without waiting for
        # real activation and recovery delays.

        self.clock_patch = patch(
            "app.services.alert_engine.time",
        )

        mocked_time = self.clock_patch.start()

        mocked_time.monotonic.side_effect = (
            lambda: self.clock
        )

        self.addCleanup(
            self.clock_patch.stop
        )


    # ==========================================
    # HELPERS
    # ==========================================

    def meter(
        self,
        value,
        quality="good",
        status="online",
    ):

        return {

            "device_id": self.rule["device_id"],

            "status": status,

            "readings": {

                "voltage_l1": {

                    "value": value,

                    "unit": "V",

                    "quality": quality,
                }
            },
        }


    async def evaluate(
        self,
        value,
        elapsed=0,
        quality="good",
        status="online",
    ):

        self.clock += elapsed

        await self.engine.evaluate_rule(

            self.rule,

            self.meter(
                value,
                quality,
                status,
            ),
        )


    def state(self):

        return self.engine.states[
            self.rule["rule_id"]
        ]


    # ==========================================
    # THRESHOLD TESTS
    # ==========================================

    def test_01_high_threshold(self):

        self.assertTrue(
            self.engine.is_triggered(
                self.rule, 255
            )
        )


    def test_02_high_threshold_equality(self):

        self.assertFalse(
            self.engine.is_triggered(
                self.rule, 253
            )
        )


    def test_03_low_threshold(self):

        rule = {
            **self.rule,
            "condition": "below",
            "threshold": 207,
        }

        self.assertTrue(
            self.engine.is_triggered(
                rule, 205
            )
        )


    def test_04_low_threshold_equality(self):

        rule = {
            **self.rule,
            "condition": "below",
            "threshold": 207,
        }

        self.assertFalse(
            self.engine.is_triggered(
                rule, 207
            )
        )


    # ==========================================
    # HYSTERESIS TESTS
    # ==========================================

    def test_05_high_alert_recovery(self):

        self.assertFalse(
            self.engine.is_recovered(
                self.rule, 251
            )
        )

        self.assertTrue(
            self.engine.is_recovered(
                self.rule, 250
            )
        )


    def test_06_low_alert_recovery(self):

        rule = {
            **self.rule,
            "condition": "below",
            "threshold": 207,
        }

        self.assertFalse(
            self.engine.is_recovered(
                rule, 209
            )
        )

        self.assertTrue(
            self.engine.is_recovered(
                rule, 210
            )
        )


    def test_07_unknown_condition(self):

        rule = {
            **self.rule,
            "condition": "unknown",
        }

        self.assertFalse(
            self.engine.is_triggered(
                rule, 255
            )
        )

        self.assertFalse(
            self.engine.is_recovered(
                rule, 250
            )
        )


    # ==========================================
    # DATA QUALITY TESTS
    # ==========================================

    def test_08_valid_reading(self):

        meter = self.meter(255)

        self.assertTrue(
            self.engine.is_valid_reading(
                meter,
                meter["readings"]["voltage_l1"],
            )
        )


    def test_09_offline_meter(self):

        meter = self.meter(
            255,
            status="offline",
        )

        self.assertFalse(
            self.engine.is_valid_reading(
                meter,
                meter["readings"]["voltage_l1"],
            )
        )


    def test_10_bad_quality(self):

        meter = self.meter(
            255,
            quality="bad",
        )

        self.assertFalse(
            self.engine.is_valid_reading(
                meter,
                meter["readings"]["voltage_l1"],
            )
        )


    def test_11_nan_measurement(self):

        meter = self.meter(float("nan"))

        self.assertFalse(
            self.engine.is_valid_reading(
                meter,
                meter["readings"]["voltage_l1"],
            )
        )


    def test_12_infinite_measurement(self):

        meter = self.meter(float("inf"))

        self.assertFalse(
            self.engine.is_valid_reading(
                meter,
                meter["readings"]["voltage_l1"],
            )
        )


    def test_13_boolean_measurement(self):

        meter = self.meter(True)

        self.assertFalse(
            self.engine.is_valid_reading(
                meter,
                meter["readings"]["voltage_l1"],
            )
        )


    # ==========================================
    # ACTIVATION DELAY
    # ==========================================

    async def test_14_activation_delay(self):

        await self.evaluate(255)

        await self.evaluate(256, elapsed=2)

        await self.evaluate(257, elapsed=2)

        self.engine.service.create_alert.assert_not_awaited()

        await self.evaluate(258, elapsed=1)

        self.engine.service.create_alert.assert_awaited_once()

        self.assertIn(
            self.rule["rule_id"],
            self.engine.active_alerts,
        )


    # ==========================================
    # RECOVERY DELAY
    # ==========================================

    async def test_15_recovery_delay(self):

        rule_id = self.rule["rule_id"]

        self.engine.active_alerts[rule_id] = (
            self.alert.copy()
        )

        await self.evaluate(250)

        await self.evaluate(249, elapsed=2)

        await self.evaluate(248, elapsed=2)

        self.engine.service.clear_alert.assert_not_awaited()

        await self.evaluate(247, elapsed=1)

        self.engine.service.clear_alert.assert_awaited_once_with(
            self.alert["alert_id"],
            247,
            self.rule,
        )

        self.assertNotIn(
            rule_id,
            self.engine.active_alerts,
        )


    # ==========================================
    # INTERRUPTED ACTIVATION
    # ==========================================

    async def test_16_interrupted_activation(self):

        await self.evaluate(255)

        await self.evaluate(256, elapsed=2)

        await self.evaluate(250, elapsed=1)

        self.assertIsNone(
            self.state()["pending_since"]
        )

        await self.evaluate(255, elapsed=2)

        self.engine.service.create_alert.assert_not_awaited()


    # ==========================================
    # MISSING MEASUREMENT
    # ==========================================

    async def test_17_missing_measurement(self):

        await self.evaluate(255)

        await self.evaluate(
            None,
            elapsed=1,
            quality="unavailable",
        )

        self.assertIsNone(
            self.state()["pending_since"]
        )

        self.assertIsNone(
            self.state()["last_sample"]
        )

        self.assertNotIn(
            self.rule["rule_id"],
            self.engine.live_values,
        )


    # ==========================================
    # STALE SAMPLE GAP
    # ==========================================

    async def test_18_stale_sample_gap(self):

        await self.evaluate(255)

        await self.evaluate(
            258,
            elapsed=6,
        )

        self.engine.service.create_alert.assert_not_awaited()

        self.assertEqual(
            self.state()["pending_since"],
            self.clock,
        )


    # ==========================================
    # STALE RULE REJECTION
    # ==========================================

    async def test_19_stale_rule_rejection(self):

        self.rule["activation_delay"] = 0

        self.engine.service.create_alert.return_value = None

        self.engine.last_rule_refresh = 100

        await self.evaluate(255)

        rule_id = self.rule["rule_id"]

        self.assertNotIn(
            rule_id,
            self.engine.active_alerts,
        )

        self.assertNotIn(
            rule_id,
            self.engine.states,
        )

        self.assertEqual(
            self.engine.last_rule_refresh,
            0,
        )


    # ==========================================
    # RULE MODIFICATION
    # ==========================================

    async def test_20_modified_rule(self):

        await self.engine.refresh_rules()

        await self.evaluate(255)

        updated_rule = {

            **self.rule,

            "threshold": 260,

            "updated_at": "revision-2",
        }

        self.engine.service.get_rules.return_value = [
            updated_rule
        ]

        await self.engine.refresh_rules()

        self.assertNotIn(
            self.rule["rule_id"],
            self.engine.states,
        )

        self.assertEqual(
            self.engine.rules[0]["threshold"],
            260,
        )


    # ==========================================
    # RULE DISABLED
    # ==========================================

    async def test_21_disabled_rule(self):

        await self.engine.refresh_rules()

        await self.evaluate(255)

        self.engine.service.get_rules.return_value = []

        await self.engine.refresh_rules()

        self.assertEqual(
            self.engine.rules,
            [],
        )

        self.assertEqual(
            self.engine.states,
            {},
        )

        self.assertEqual(
            self.engine.live_values,
            {},
        )


    # ==========================================
    # ACTIVE ALERT SYNCHRONIZATION
    # ==========================================

    async def test_22_active_alert_sync(self):

        self.engine.service.get_active_alerts.return_value = [
            self.alert.copy()
        ]

        await self.engine.refresh_rules()

        self.assertIn(
            self.rule["rule_id"],
            self.engine.active_alerts,
        )

        self.engine.service.get_active_alerts.return_value = []

        await self.engine.refresh_rules()

        self.assertEqual(
            self.engine.active_alerts,
            {},
        )


    # ==========================================
    # INTERRUPTED RECOVERY
    # ==========================================

    async def test_23_interrupted_recovery(self):

        rule_id = self.rule["rule_id"]

        self.engine.active_alerts[rule_id] = (
            self.alert.copy()
        )

        await self.evaluate(249)

        await self.evaluate(248, elapsed=2)

        # Voltage rises above recovery threshold.

        await self.evaluate(252, elapsed=1)

        self.assertIsNone(
            self.state()["recovery_since"]
        )

        await self.evaluate(249, elapsed=2)

        self.engine.service.clear_alert.assert_not_awaited()

        self.assertIn(
            rule_id,
            self.engine.active_alerts,
        )


if __name__ == "__main__":

    unittest.main(verbosity=2)
