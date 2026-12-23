import asyncio

from uuid import UUID, uuid4

from sqlalchemy import select

from app.database import (
    AsyncSessionLocal,
    close_db,
)

from app.models.alert_event import AlertEvent

from app.scripts.test_alert_concurrency import (
    AlertConcurrencyTest,
)


class AlertAcknowledgementTest(AlertConcurrencyTest):

    async def create_test_alert(self):

        result = await self.service.create_alert(
            self.rule,
            260.0,
            "V",
        )

        if result is None:

            raise RuntimeError(
                "Failed to create test alert"
            )

        self.alert_id = result["alert_id"]

        print(
            f"Test alert created: {self.alert_id}"
        )

    async def get_acknowledgement_events(self):

        async with AsyncSessionLocal() as session:

            query = (
                select(AlertEvent)
                .where(
                    AlertEvent.alert_id
                    == UUID(self.alert_id),

                    AlertEvent.event_type
                    == "acknowledged",
                )
                .order_by(
                    AlertEvent.event_at
                )
            )

            result = await session.execute(query)

            return [
                {
                    "performed_by": event.performed_by,
                    "event_at": event.event_at,
                    "details": event.details,
                }

                for event in result.scalars().all()
            ]

    async def test_acknowledgement(self):

        print("\n--- Authenticated acknowledgement ---")
        
        result = await self.service.acknowledge_alert(
            self.alert_id,
            user_id=1001,
            username="test_admin_1",
        )

        self.check(
            result is not None,
            "Valid acknowledgement successful",
        )

        if result is None:

            raise RuntimeError(
                "Acknowledgement failed"
            )

        self.check(
            result["acknowledged"] is True,
            "Acknowledgement status is true",
        )

        self.check(
            result["acknowledged_by"] == "test_admin_1",
            "Correct username recorded",
        )

        self.check(
            result["acknowledged_at"] is not None,
            "Acknowledgement timestamp recorded",
        )

        self.check(
            result["status"] == "active",
            "Acknowledgement does not clear alert",
        )

        events = await self.get_acknowledgement_events()

        self.check(
            len(events) == 1,
            "Exactly one acknowledgement event",
        )

        event = events[0] if events else {}

        self.check(
            event.get("performed_by") == "test_admin_1",
            "Correct event actor recorded",
        )

        details = event.get("details") or {}

        self.check(
            details.get("user_id") == 1001,
            "Correct user ID recorded",
        )

        self.check(
            details.get("authenticated") is True,
            "Authenticated metadata recorded",
        )
        
        return result

    async def test_repeated_acknowledgement(
        self,
        original,
    ):

        print("\n--- Repeated acknowledgement ---")
        print(
            "Original timestamp:",
            original["acknowledged_at"],
            )
        
       

        result = await self.service.acknowledge_alert(
            self.alert_id,
            user_id=1002,
            username="test_admin_2",
        )
        print(
                "Returned timestamp:",
                result["acknowledged_at"],
                )
        self.check(
            result is not None
            and result["acknowledged_by"]
            == original["acknowledged_by"],

            "Original acknowledgement identity preserved",
        )

        self.check(
            result is not None
            and result["acknowledged_at"]
            == original["acknowledged_at"],

            "Original acknowledgement timestamp preserved",
        )

   
    async def test_concurrent_acknowledgement(self):

        print("\n--- Concurrent acknowledgement ---")

        # Clear the previous test alert.

        cleared = await self.service.clear_alert(
            self.alert_id,
            249.0,
            self.rule,
        )

        if not cleared:

            raise RuntimeError(
                "Unable to clear previous test alert"
            )

        # Create a fresh unacknowledged alert.

        await self.create_test_alert()

        results = await asyncio.gather(
            *[
                self.service.acknowledge_alert(
                    self.alert_id,
                    user_id=2000 + index,
                    username=f"test_admin_{index}",
                )

                for index in range(20)
            ]
        )

        events = await self.get_acknowledgement_events()

        valid_results = [
            result
            for result in results
            if result is not None
        ]

        usernames = {
            result["acknowledged_by"]
            for result in valid_results
        }

        timestamps = {
            result["acknowledged_at"]
            for result in valid_results
        }
        print("Unique timestamps:", timestamps)

        self.check(
            len(valid_results) == 20

            and len(events) == 1

            and len(usernames) == 1

            and len(timestamps) == 1

            and events[0]["performed_by"] in usernames

            and all(
                result["acknowledged"] is True
                for result in valid_results
            ),

            "20 concurrent requests preserve one acknowledgement",
        )

        print(
            f"Winning acknowledgement user: {usernames}"
        )

        print(
            f"Acknowledgement events: {len(events)}"
        )

    async def test_invalid_requests(self):

        print("\n--- Invalid acknowledgement requests ---")

        result = await self.service.acknowledge_alert(
            str(uuid4()),
            user_id=1001,
            username="test_admin",
        )

        self.check(
            result is None,
            "Unknown alert ID rejected",
        )

        result = await self.service.acknowledge_alert(
            "invalid-uuid",
            user_id=1001,
            username="test_admin",
        )

        self.check(
            result is None,
            "Invalid alert UUID rejected",
        )

        try:

            await self.service.acknowledge_alert(
                self.alert_id,
                user_id=0,
                username="test_admin",
            )

        except ValueError:

            self.check(
                True,
                "Invalid user ID rejected",
            )

        else:

            self.check(
                False,
                "Invalid user ID rejected",
            )

        try:

            await self.service.acknowledge_alert(
                self.alert_id,
                user_id=1001,
                username="",
            )

        except ValueError:

            self.check(
                True,
                "Invalid username rejected",
            )

        else:

            self.check(
                False,
                "Invalid username rejected",
            )

    async def run(self):

        verified = False

        try:

            await self.verify_database()

            verified = True

            await self.setup()

            await self.create_test_alert()

            original = await self.test_acknowledgement()

            await self.test_repeated_acknowledgement(
                original
            )

            await self.test_concurrent_acknowledgement()

            await self.test_invalid_requests()

        finally:

            try:

                if verified:

                    await self.cleanup()

            finally:

                await close_db()

        print("\n" + "=" * 60)

        print("ACKNOWLEDGEMENT TEST SUMMARY")

        print(f"Passed : {self.passed}")

        print(f"Failed : {self.failed}")

        print(
            f"Total  : {self.passed + self.failed}"
        )

        print("=" * 60)

        if self.failed:

            raise SystemExit(1)


async def main():

    test = AlertAcknowledgementTest()

    await test.run()


if __name__ == "__main__":

    asyncio.run(
        main(),
        loop_factory=asyncio.SelectorEventLoop,
    )