
class DashboardService:

    PARAMETERS = {
        # General
        "frequency": ("Frequency", "Hz", "general", 3),
        "power_factor": ("Power Factor", "PF", "general", 3),

        # Phase-to-neutral voltage
        "voltage_l1": ("R-N Voltage", "V", "voltage_ln", 3),
        "voltage_l2": ("Y-N Voltage", "V", "voltage_ln", 3),
        "voltage_l3": ("B-N Voltage", "V", "voltage_ln", 3),
        "voltage_avg": ("Average L-N Voltage", "V", "voltage_ln", 3),

        # Phase-to-phase voltage
        "voltage_l12": ("R-Y Voltage", "V", "voltage_ll", 3),
        "voltage_l23": ("Y-B Voltage", "V", "voltage_ll", 3),
        "voltage_l31": ("B-R Voltage", "V", "voltage_ll", 3),
        "voltage_ll_avg": ("Average L-L Voltage", "V", "voltage_ll", 3),

        # Current
        "current_l1": ("R Phase Current", "A", "current", 6),
        "current_l2": ("Y Phase Current", "A", "current", 6),
        "current_l3": ("B Phase Current", "A", "current", 6),
        "current_neutral": ("Neutral Current", "A", "current", 6),
        "current_avg": ("Average Current", "A", "current", 6),

        # Voltage THD
        "voltage_thd_l1": ("R Phase Voltage THD", "%", "voltage_thd", 3),
        "voltage_thd_l2": ("Y Phase Voltage THD", "%", "voltage_thd", 3),
        "voltage_thd_l3": ("B Phase Voltage THD", "%", "voltage_thd", 3),
        "voltage_thd_avg": ("Average Voltage THD", "%", "voltage_thd", 3),

        # Current THD
        "current_thd_l1": ("R Phase Current THD", "%", "current_thd", 3),
        "current_thd_l2": ("Y Phase Current THD", "%", "current_thd", 3),
        "current_thd_l3": ("B Phase Current THD", "%", "current_thd", 3),
        "current_thd_avg": ("Average Current THD", "%", "current_thd", 3),

        # Power and energy
        "active_power": ("Active Power", "kW", "power_energy", 6),
        "total_energy": ("Active Energy", "kWh", "power_energy", 6),
        "apparent_energy": ("Apparent Energy", "kVAh", "power_energy", 6)
    }

    GROUPS = {
        "general": "General Parameters",
        "voltage_ln": "Phase to Neutral Voltage",
        "voltage_ll": "Phase to Phase Voltage",
        "current": "Current",
        "voltage_thd": "Voltage THD",
        "current_thd": "Current THD",
        "power_energy": "Power and Energy",
        "additional": "Additional Parameters"
    }

    def __init__(
        self,
        connection_manager,
        data_collector,
        driver_registry
    ):

        self.connection_manager = connection_manager
        self.data_collector = data_collector
        self.driver_registry = driver_registry

    def get_parameter_metadata(self):

        return {
            "groups": [
                {
                    "id": group_id,
                    "label": label
                }
                for group_id, label in self.GROUPS.items()
            ],
            "parameters": {
                name: {
                    "label": config[0],
                    "unit": config[1],
                    "group": config[2],
                    "precision": config[3]
                }
                for name, config in self.PARAMETERS.items()
            }
        }

    def get_driver(self, driver_id):

        for driver in self.driver_registry.get_all_drivers():

            if driver["driver_id"] == driver_id:
                return driver

        return {}

    def format_parameter(
        self,
        name,
        reading,
        status
    ):

        reading = reading or {}

        config = self.PARAMETERS.get(
            name,
            (
                name.replace("_", " ").title(),
                reading.get("unit", ""),
                "additional",
                4
            )
        )

        value = reading.get("value")

        quality = reading.get(
            "quality", "unavailable"
        )

        if status != "online":

            if quality == "good":
                quality = "stale"

            value = None

        elif quality != "good":

            value = None

        return {
            "name": name,
            "label": config[0],
            "value": value,
            "unit": reading.get("unit") or config[1],
            "group": config[2],
            "precision": config[3],
            "quality": quality
        }

    def format_meter(self, snapshot):

        device = snapshot["device"]

        status = snapshot.get(
            "status", "unknown"
        )

        readings = snapshot.get("readings") or {}

        driver = self.get_driver(
            snapshot["driver_id"]
        )

        # Include configured parameters even if
        # the meter is offline or has not responded.

        configured = {
            **driver.get("registers", {}),
            **driver.get("calculated_parameters", {})
        }

        available = set(configured) | set(readings)

        # Maintain a consistent display order.

        ordered_names = [
            name
            for name in self.PARAMETERS
            if name in available
        ]

        ordered_names.extend(
            sorted(
                available - set(ordered_names)
            )
        )

        parameters = {}

        groups = {
            group_id: []
            for group_id in self.GROUPS
        }

        for name in ordered_names:

            reading = readings.get(
                name,
                {
                    "value": None,
                    "unit": configured.get(
                        name, {}
                    ).get("unit", ""),
                    "quality": "unavailable"
                }
            )

            parameter = self.format_parameter(
                name,
                reading,
                status
            )

            parameters[name] = parameter

            groups[parameter["group"]].append(name)

        return {
            "device_id": snapshot["device_id"],

            "database_device_id": device.get(
                "database_device_id"
            ),

            "device_name": device.get(
                "device_name",
                device.get("model_name", "Unknown Meter")
            ),

            "manufacturer": device.get(
                "manufacturer", "Unknown"
            ),

            "model": driver.get(
                "hardware_model",
                device.get("model_name", "Unknown")
            ),

            "ip_address": device["ip_address"],

            "port": device.get("port", 502),

            "unit_id": device.get("unit_id", 1),

            "protocol": device.get(
                "protocol", "Modbus TCP"
            ),

            "driver_id": snapshot["driver_id"],

            "status": status,

            "read_time_ms": snapshot.get(
                "read_time_ms"
            ),

            "last_success": snapshot.get(
                "last_success"
            ),

            "last_error": snapshot.get(
                "last_error"
            ),

            "total_parameters": len(parameters),

            "parameters": parameters,

            "groups": [
                {
                    "id": group_id,
                    "label": self.GROUPS[group_id],
                    "parameters": names
                }
                for group_id, names in groups.items()
                if names
            ]
        }

    def get_overview(self):

        snapshot = (
            self.data_collector.get_latest_snapshot()
            or {}
        )

        devices = (
            self.connection_manager.get_latest_data()
        )

        meters = [
            self.format_meter(device)
            for device in devices
        ]

        online = sum(
            meter["status"] == "online"
            for meter in meters
        )

        offline = sum(
            meter["status"] == "offline"
            for meter in meters
        )

        return {
            "success": True,
            "timestamp": snapshot.get("timestamp"),
            "cycle_count": snapshot.get("cycle_count", 0),
            "cycle_time_ms": snapshot.get("cycle_time_ms"),
            "total_devices": len(meters),
            "online_devices": online,
            "offline_devices": offline,
            "other_devices": len(meters) - online - offline,
            "meters": meters
        }

    def get_meter(self, device_id):

        devices = (
            self.connection_manager.get_latest_data()
        )

        for device in devices:

            if device["device_id"] == device_id:

                return self.format_meter(device)

        return None
