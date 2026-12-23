import asyncio
from uuid import uuid4, UUID

from sqlalchemy import select, func, text

from app.config import settings
from app.database import AsyncSessionLocal, close_db

from app.models.device import Device
from app.models.alert_rule import AlertRule
from app.models.alert import Alert
from app.models.alert_event import AlertEvent

from app.services.alert_service import AlertService


class AlertConcurrencyTest:

    def __init__(self):

        self.service = AlertService()

        self.device_id = uuid4()
        self.rule_id = uuid4()

        self.rule = None
        self.alert_id = None

        self.passed = 0
        self.failed = 0

    def check(self, condition, name):

        if condition:

            self.passed += 1

            print(f"[PASS] {name}")

        else:

            self.failed += 1

            print(f"[FAIL] {name}")

    async def verify_database(self):

        if settings.DB_NAME != "industrial_iot_test":

            raise RuntimeError(
                "Unsafe database configuration"
            )

        async with AsyncSessionLocal() as session:

            result = await session.execute(
                text("SELECT current_database()")
            )

            database = result.scalar_one()

            if database != "industrial_iot_test":

                raise RuntimeError(
                    f"Unsafe database connection: {database}"
                )

            print(f"Connected to: {database}")

    async def setup(self):

        async with AsyncSessionLocal() as session:

            async with session.begin():

                # Serialize fixture allocation so concurrent
                # test runs cannot select the same endpoint.
                await session.execute(
                    text(
                        "SELECT pg_advisory_xact_lock(840150)"
                    )
                )

                result = await session.execute(
                    select(Device.port).where(
                        Device.ip_address == "127.0.0.1",
                        Device.unit_id == 1,
                    )
                )

                used_ports = set(result.scalars().all())

                port = next(
                    (
                        p for p in range(20000, 30000)
                        if p not in used_ports
                    ),
                    None,
                )

                if port is None:
                    raise RuntimeError(
                        "No available test endpoint"
                    )

                device = Device(
                    device_id=self.device_id,
                    device_name=(
                        f"TEST_METER_{uuid4().hex[:8]}"
                    ),
                    manufacturer="Test",
                    model="Concurrency Simulator",
                    ip_address="127.0.0.1",
                    port=port,
                    unit_id=1,
                    protocol="Modbus TCP",
                    driver_id="test_driver",
                    enabled=True,
                )

                session.add(device)

                await session.flush()

                rule = AlertRule(
                    rule_id=self.rule_id,
                    device_id=self.device_id,
                    rule_name="TEST_HIGH_VOLTAGE",
                    parameter="voltage_l1",
                    condition="above",
                    threshold=253.0,
                    severity="critical",
                    activation_delay=0,
                    recovery_delay=0,
                    hysteresis=3.0,
                    enabled=True,
                )

                session.add(rule)

                await session.flush()

                await session.refresh(rule)

                self.rule = self.service.serialize_rule(
                    rule,
                    device,
                )

        print("Test meter and rule created")

    async def count_alerts(self, status=None):

        async with AsyncSessionLocal() as session:

            query = select(
                func.count(Alert.alert_id)
            ).where(
                Alert.rule_id == self.rule_id
            )

            if status is not None:

                query = query.where(
                    Alert.status == status
                )

            result = await session.execute(query)

            return result.scalar_one()

    async def count_events(self, event_type):

        async with AsyncSessionLocal() as session:

            query = (
                select(func.count(AlertEvent.event_id))
                .join(
                    Alert,
                    AlertEvent.alert_id == Alert.alert_id,
                )
                .where(
                    Alert.rule_id == self.rule_id,
                    AlertEvent.event_type == event_type,
                )
            )

            result = await session.execute(query)

            return result.scalar_one()

    async def update_rule(self, **changes):

        async with AsyncSessionLocal() as session:

            async with session.begin():

                rule = await session.get(
                    AlertRule,
                    self.rule_id,
                    with_for_update=True,
                )

                for key, value in changes.items():

                    setattr(rule, key, value)

                await session.flush()

                await session.refresh(rule)

                device = await session.get(
                    Device,
                    self.device_id,
                )

                return self.service.serialize_rule(
                    rule,
                    device,
                )

    async def test_concurrent_creation(self):

        print("\n--- Concurrent creation ---")

        results = await asyncio.gather(
            *[
                self.service.create_alert(
                    self.rule,
                    260.0,
                    "V",
                )
                for _ in range(20)
            ]
        )

        valid_results = [
            result
            for result in results
            if result is not None
        ]

        self.check(
            len(valid_results) == 20,
            "All 20 operations returned an alert",
        )

        alert_ids = {
            result["alert_id"]
            for result in valid_results
        }

        self.check(
            len(alert_ids) == 1,
            "All operations returned the same alert ID",
        )

        self.check(
            await self.count_alerts("active") == 1,
            "Only one active alert exists",
        )

        self.check(
            await self.count_events("triggered") == 1,
            "Only one triggered event exists",
        )

        if len(alert_ids) != 1:

            raise RuntimeError(
                "Cannot safely continue recovery tests"
            )

        self.alert_id = next(iter(alert_ids))

    async def test_invalid_measurements(self):

        print("\n--- Invalid measurements ---")

        values = [
            float("nan"),
            float("inf"),
            float("-inf"),
            True,
            None,
        ]

        for value in values:

            result = await self.service.create_alert(
                self.rule,
                value,
                "V",
            )

            self.check(
                result is None,
                f"Rejected invalid value: {value}",
            )

    async def test_invalid_recovery(self):

        print("\n--- Invalid recovery ---")

        result = await self.service.clear_alert(
            self.alert_id,
            252.0,
            self.rule,
        )

        self.check(
            result is False,
            "Rejected value inside hysteresis zone",
        )

        self.check(
            await self.count_alerts("active") == 1,
            "Alert remains active",
        )

        self.check(
            await self.count_events("cleared") == 0,
            "No incorrect recovery event created",
        )

    async def test_concurrent_recovery(self):

        print("\n--- Concurrent recovery ---")

        results = await asyncio.gather(
            *[
                self.service.clear_alert(
                    self.alert_id,
                    249.0,
                    self.rule,
                )
                for _ in range(20)
            ]
        )

        self.check(
            all(result is True for result in results),
            "All recovery operations completed",
        )

        self.check(
            await self.count_alerts("active") == 0,
            "No active alerts remain",
        )

        self.check(
            await self.count_alerts("cleared") == 1,
            "Exactly one cleared alert exists",
        )

        self.check(
            await self.count_events("cleared") == 1,
            "Exactly one cleared event exists",
        )

    async def test_disabled_rule(self):

        print("\n--- Disabled rule ---")

        cached_rule = self.rule.copy()

        await self.update_rule(enabled=False)

        result = await self.service.create_alert(
            cached_rule,
            260.0,
            "V",
        )

        self.check(
            result is None,
            "Disabled rule rejected stale alert creation",
        )

        self.check(
            await self.count_alerts("active") == 0,
            "Disabled rule has no active alerts",
        )

        self.rule = await self.update_rule(
            enabled=True
        )

    async def test_modified_rule(self):

        print("\n--- Modified rule ---")

        cached_rule = self.rule.copy()

        self.rule = await self.update_rule(
            threshold=270.0
        )

        result = await self.service.create_alert(
            cached_rule,
            260.0,
            "V",
        )

        self.check(
            result is None,
            "Outdated rule configuration rejected",
        )

        result = await self.service.create_alert(
            self.rule,
            260.0,
            "V",
        )

        self.check(
            result is None,
            "Value below current threshold rejected",
        )

    async def test_new_violation(self):

        print("\n--- New violation ---")

        result = await self.service.create_alert(
            self.rule,
            280.0,
            "V",
        )

        self.check(
            result is not None,
            "New violation generated an alert",
        )

        self.check(
            result is not None
            and result["alert_id"] != self.alert_id,
            "New alert has a different ID",
        )

        self.check(
            await self.count_alerts() == 2,
            "Previous alert history preserved",
        )

        self.check(
            await self.count_alerts("active") == 1,
            "Only one new active alert exists",
        )

        self.check(
            await self.count_events("triggered") == 2,
            "Two legitimate triggered events exist",
        )

    async def cleanup(self):

        print("\n--- Cleaning test records ---")

        async with AsyncSessionLocal() as session:

            async with session.begin():

                await session.execute(
                    text("""
                        DELETE FROM alert_events
                        WHERE alert_id IN (
                            SELECT alert_id
                            FROM alerts
                            WHERE rule_id = :rule_id
                        )
                    """),
                    {"rule_id": self.rule_id},
                )

                await session.execute(
                    text("""
                        DELETE FROM alerts
                        WHERE rule_id = :rule_id
                    """),
                    {"rule_id": self.rule_id},
                )

                await session.execute(
                    text("""
                        DELETE FROM alert_rules
                        WHERE rule_id = :rule_id
                    """),
                    {"rule_id": self.rule_id},
                )

                await session.execute(
                    text("""
                        DELETE FROM devices
                        WHERE device_id = :device_id
                    """),
                    {"device_id": self.device_id},
                )

        print("Test records removed")

    async def run(self):

        verified = False

        try:

            await self.verify_database()

            verified = True

            await self.setup()

            await self.test_concurrent_creation()

            await self.test_invalid_measurements()

            await self.test_invalid_recovery()

            await self.test_concurrent_recovery()

            await self.test_disabled_rule()

            await self.test_modified_rule()

            await self.test_new_violation()

        finally:

            try:

                if verified:

                    await self.cleanup()

            finally:

                await close_db()

        print("\n" + "=" * 50)

        print("CONCURRENCY TEST SUMMARY")

        print(f"Passed : {self.passed}")

        print(f"Failed : {self.failed}")

        print(
            f"Total  : {self.passed + self.failed}"
        )

        print("=" * 50)

        if self.failed:

            raise SystemExit(1)


async def main():

    test = AlertConcurrencyTest()

    await test.run()


if __name__ == "__main__":

    asyncio.run(
        main(),
        loop_factory=asyncio.SelectorEventLoop,
    )