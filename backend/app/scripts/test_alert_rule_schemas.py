
from uuid import uuid4

from pydantic import ValidationError

from app.schemas.alert_rule import (
    AlertRuleCreate,
    AlertRuleUpdate,
    AlertRuleStatusUpdate,
)


passed = 0
failed = 0


def check(name, callback):

    global passed, failed

    try:

        callback()

        passed += 1

        print(f"[PASS] {name}")

    except Exception as error:

        failed += 1

        print(f"[FAIL] {name}: {error}")


def expect_invalid(schema, payload):

    try:

        schema.model_validate(payload)

    except ValidationError:

        return

    raise AssertionError(
        "Invalid payload was accepted"
    )


base_payload = {
    "device_id": str(uuid4()),
    "rule_name": "High Voltage L1",
    "parameter": "voltage_l1",
    "condition": "above",
    "threshold": 253,
    "severity": "critical",
    "activation_delay": 5,
    "recovery_delay": 10,
    "hysteresis": 3,
    "enabled": False,
}


def test_above_rule():

    rule = AlertRuleCreate(**base_payload)

    assert rule.threshold == 253

    assert rule.recovery_threshold == 250

    assert rule.enabled is False


def test_below_rule():

    rule = AlertRuleCreate(
        **{
            **base_payload,
            "condition": "below",
            "threshold": 207,
        }
    )

    assert rule.recovery_threshold == 210


def test_update():

    update = AlertRuleUpdate(
        threshold=255,
        hysteresis=4,
    )

    data = update.model_dump(
        exclude_unset=True
    )

    assert data == {
        "threshold": 255,
        "hysteresis": 4,
    }


def test_enable():

    status = AlertRuleStatusUpdate(
        enabled=True
    )

    assert status.enabled is True


def test_disable():

    status = AlertRuleStatusUpdate(
        enabled=False
    )

    assert status.enabled is False


print("\nALERT RULE SCHEMA TESTS\n")


check(
    "Valid above-threshold rule",
    test_above_rule,
)

check(
    "Valid below-threshold rule",
    test_below_rule,
)

check(
    "Valid partial update",
    test_update,
)

check(
    "Enable rule",
    test_enable,
)

check(
    "Disable rule",
    test_disable,
)


invalid_fields = [

    ("Invalid condition", "condition", "equal"),

    ("Invalid severity", "severity", "unknown"),

    ("Negative activation delay", "activation_delay", -5),

    ("Negative recovery delay", "recovery_delay", -5),

    ("Negative hysteresis", "hysteresis", -3),

    ("Infinite threshold", "threshold", float("inf")),

    ("NaN threshold", "threshold", float("nan")),

    ("Boolean threshold", "threshold", True),

    ("Empty rule name", "rule_name", ""),

    ("Invalid parameter", "parameter", "voltage l1"),

    ("Invalid device UUID", "device_id", "invalid"),

    ("Excessive delay", "activation_delay", 90000),

    ("Unknown field", "unknown_field", "test"),

]


for name, field, value in invalid_fields:

    check(
        name,
        lambda field=field, value=value:
            expect_invalid(
                AlertRuleCreate,
                {
                    **base_payload,
                    field: value,
                }
            )
    )


check(
    "Empty update rejected",
    lambda: expect_invalid(
        AlertRuleUpdate,
        {}
    )
)

check(
    "Null update rejected",
    lambda: expect_invalid(
        AlertRuleUpdate,
        {"threshold": None}
    )
)

check(
    "Device reassignment rejected",
    lambda: expect_invalid(
        AlertRuleUpdate,
        {"device_id": str(uuid4())}
    )
)

check(
    "Invalid status rejected",
    lambda: expect_invalid(
        AlertRuleStatusUpdate,
        {"enabled": "yes"}
    )
)

check(
    "Overflowing recovery threshold rejected",
    lambda: expect_invalid(
        AlertRuleCreate,
        {
            **base_payload,
            "condition": "below",
            "threshold": 1e308,
            "hysteresis": 1e308,
        }
    )
)


print("\n" + "=" * 45)

print(f"Total tests : {passed + failed}")
print(f"Passed      : {passed}")
print(f"Failed      : {failed}")

print("=" * 45)


if failed:

    raise SystemExit(1)
