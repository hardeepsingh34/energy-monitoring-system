
from types import SimpleNamespace

from fastapi import HTTPException

from app.services.alert_parameter_service import (
    AlertParameterService,
)


class TestDriverRegistry:

    def get_all_drivers(self):

        return [

            {
                "driver_id": "test_meter",

                "registers": {

                    "voltage_l1": {
                        "unit": "V"
                    },

                    "current_l1": {
                        "unit": "A"
                    },

                    "frequency": {
                        "unit": "Hz"
                    },
                },

                "calculated_parameters": {

                    "voltage_avg": {
                        "unit": "V"
                    },

                    "reactive_power": {
                        "unit": "kVAr"
                    },
                },
            }
        ]


def main():

    service = AlertParameterService(
        TestDriverRegistry()
    )

    device = SimpleNamespace(

        driver_id="test_meter",

        device_name="TEST-METER",
    )

    print("\nALERT PARAMETER SERVICE TEST\n")


    # TEST 1: Find driver

    driver = service.get_driver(
        "test_meter"
    )

    assert driver["driver_id"] == "test_meter"

    print("[PASS] Find registered driver")


    # TEST 2: Combine parameters

    parameters = service.get_configured_parameters(
        "test_meter"
    )

    assert len(parameters) == 5

    print("[PASS] Combine driver parameters")


    # TEST 3: Validate register parameter

    result = service.validate_parameter(

        device,

        "voltage_l1",
    )

    assert result["unit"] == "V"

    assert result["source"] == "register"

    assert result["label"] == "R-N Voltage"

    print("[PASS] Validate register parameter")


    # TEST 4: Validate calculated parameter

    result = service.validate_parameter(

        device,

        "voltage_avg",
    )

    assert result["source"] == "calculated"

    print("[PASS] Validate calculated parameter")


    # TEST 5: Additional parameter

    result = service.validate_parameter(

        device,

        "reactive_power",
    )

    assert result["group"] == "additional"

    assert result["unit"] == "kVAr"

    print("[PASS] Support additional parameter")


    # TEST 6: Unsupported parameter

    try:

        service.validate_parameter(

            device,

            "invalid_parameter",
        )

    except HTTPException as error:

        assert error.status_code == 422

        print("[PASS] Reject unsupported parameter")

    else:

        raise AssertionError(
            "Unsupported parameter accepted"
        )


    # TEST 7: Unknown driver

    try:

        service.get_driver(
            "unknown_driver"
        )

    except HTTPException as error:

        assert error.status_code == 409

        print("[PASS] Reject unknown driver")

    else:

        raise AssertionError(
            "Unknown driver accepted"
        )


    print("\n" + "=" * 45)

    print("Total tests : 7")

    print("Passed      : 7")

    print("Failed      : 0")

    print("=" * 45)


if __name__ == "__main__":

    main()
