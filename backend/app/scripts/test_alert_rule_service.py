
import asyncio

from uuid import uuid4

from fastapi import HTTPException

from sqlalchemy import select

from app.database import (
    AsyncSessionLocal,
    close_db,
)

from app.models.device import Device

from app.schemas.alert_rule import (
    AlertRuleCreate,
    AlertRuleUpdate,
)

from app.services.alert_rule_service import (
    AlertRuleService,
)


async def main():

    service = AlertRuleService()

    created_rule_id = None

    print("\nALERT RULE SERVICE TEST\n")

    try:

        # ==================================
        # FIND REGISTERED METER
        # ==================================

        async with AsyncSessionLocal() as session:

            query = select(Device).where(
                Device.enabled.is_(True)
            ).limit(1)

            result = await session.execute(query)

            device = result.scalar_one_or_none()

            if device is None:

                raise RuntimeError(
                    "No enabled meter found. "
                    "Register a meter first."
                )

            device_id = device.device_id

            device_name = device.device_name

        print(f"Test meter: {device_name}")

        print(f"Device ID: {device_id}\n")


        # ==================================
        # TEST 1: CREATE RULE
        # ==================================

        payload = AlertRuleCreate(

            device_id=device_id,

            rule_name=(
                f"TEST_ALERT_{uuid4().hex[:8]}"
            ),

            parameter="voltage_l1",

            condition="above",

            threshold=253,

            severity="critical",

            activation_delay=5,

            recovery_delay=10,

            hysteresis=3,

            enabled=False,
        )

        created = await service.create_rule(
            payload
        )

        created_rule_id = created.rule_id

        assert created.enabled is False

        assert created.recovery_threshold == 250

        print("[PASS] Create disabled alert rule")


        # ==================================
        # TEST 2: GET SINGLE RULE
        # ==================================

        rule = await service.get_rule(
            created_rule_id
        )

        assert rule.rule_id == created_rule_id

        assert rule.threshold == 253

        print("[PASS] Retrieve individual rule")


        # ==================================
        # TEST 3: LIST RULES
        # ==================================

        response = await service.get_rules(
            device_id=device_id
        )

        assert any(

            rule.rule_id == created_rule_id

            for rule in response.rules
        )

        print("[PASS] Retrieve all meter rules")


        # ==================================
        # TEST 4: DISABLED FILTER
        # ==================================

        response = await service.get_rules(

            device_id=device_id,

            enabled=False,
        )

        assert any(

            rule.rule_id == created_rule_id

            for rule in response.rules
        )

        assert all(

            not rule.enabled

            for rule in response.rules
        )

        print("[PASS] Filter disabled rules")


        # ==================================
        # TEST 5: ENABLED FILTER
        # ==================================

        response = await service.get_rules(

            device_id=device_id,

            enabled=True,
        )

        assert all(

            rule.enabled

            for rule in response.rules
        )

        assert all(

            rule.rule_id != created_rule_id

            for rule in response.rules
        )

        print("[PASS] Filter enabled rules")


        # ==================================
        # TEST 6: UPDATE RULE
        # ==================================

        updated = await service.update_rule(

            created_rule_id,

            AlertRuleUpdate(

                threshold=255,

                activation_delay=10,
            ),
        )

        assert updated.threshold == 255

        assert updated.activation_delay == 10

        assert updated.hysteresis == 3

        assert updated.recovery_threshold == 252

        print("[PASS] Update rule configuration")


        # ==================================
        # TEST 7: INVALID METER
        # ==================================

        invalid_payload = payload.model_copy(

            update={
                "device_id": uuid4()
            }
        )

        try:

            await service.create_rule(
                invalid_payload
            )

        except HTTPException as error:

            assert error.status_code == 404

            print("[PASS] Reject unknown meter")

        else:

            raise AssertionError(
                "Unknown meter was accepted"
            )


        # ==================================
        # TEST 8: INVALID RULE
        # ==================================

        try:

            await service.get_rule(uuid4())

        except HTTPException as error:

            assert error.status_code == 404

            print("[PASS] Reject unknown rule")

        else:

            raise AssertionError(
                "Unknown rule was accepted"
            )


        # ==================================
        # TEST 9: IDEMPOTENT DISABLE
        # ==================================

        disabled = await service.set_rule_status(

            created_rule_id,

            False,
        )

        assert disabled.enabled is False

        print("[PASS] Disable already disabled rule")


        # ==================================
        # TEST 10: DELETE RULE
        # ==================================

        deleted = await service.delete_rule(
            created_rule_id
        )

        assert deleted.success is True

        print("[PASS] Delete unused rule")


        # ==================================
        # TEST 11: VERIFY DELETION
        # ==================================

        try:

            await service.get_rule(
                created_rule_id
            )

        except HTTPException as error:

            assert error.status_code == 404

            print("[PASS] Verify rule deletion")

        else:

            raise AssertionError(
                "Deleted rule still exists"
            )

        created_rule_id = None

        print("\n" + "=" * 45)

        print("Total tests : 11")

        print("Passed      : 11")

        print("Failed      : 0")

        print("=" * 45)

    finally:

        try:

            if created_rule_id is not None:

                try:

                    await service.delete_rule(
                        created_rule_id
                    )

                    print(
                        "\nTemporary test rule removed."
                    )

                except HTTPException as error:

                    if error.status_code != 404:

                        print(
                            "Cleanup failed:",
                            error.detail,
                        )

                        print(
                            "Test rule ID:",
                            created_rule_id,
                        )

        finally:

            await close_db()


if __name__ == "__main__":

    asyncio.run(

        main(),

        loop_factory=asyncio.SelectorEventLoop,
    )
