import json

from pathlib import Path


class DriverRegistry:

    def __init__(self):

        self.driver_directory = Path(
            __file__
        ).resolve().parent

        self.drivers = {}

        self.load_drivers()

    @staticmethod
    def normalize(value):

        return str(value or "").strip().casefold()

    def load_drivers(self):

        self.drivers.clear()

        for file_path in sorted(
            self.driver_directory.rglob("*.json")
        ):

            try:

                with open(
                    file_path,
                    "r",
                    encoding="utf-8"
                ) as file:

                    driver = json.load(file)

                manufacturer = self.normalize(
                    driver["manufacturer"]
                )

                model = self.normalize(
                    driver["model"]
                )

                key = (manufacturer, model)

                if key in self.drivers:

                    raise ValueError(
                        f"Duplicate driver: {key}"
                    )

                self.drivers[key] = driver

                print(
                    f"Driver loaded: "
                    f"{driver['driver_id']}"
                )

            except (
                OSError,
                ValueError,
                KeyError,
                TypeError
            ) as error:

                print(
                    f"Driver loading error: "
                    f"{file_path.name} | {error}"
                )

    def find_driver(self, manufacturer, model):

        key = (
            self.normalize(manufacturer),
            self.normalize(model)
        )

        return self.drivers.get(key)

    def match_device(self, device):

        return self.find_driver(
            manufacturer=device.get("manufacturer"),
            model=device.get("model_name")
        )

    def get_all_drivers(self):

        return list(self.drivers.values())

    def reload(self):

        self.load_drivers()