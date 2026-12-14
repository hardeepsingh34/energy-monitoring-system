POWER_QUALITY_THRESHOLDS = {
    "power_factor": {
        "label": "Power Factor",
        "warning": 0.95,
        "critical": 0.85,
        "direction": "low",
        "weight": 25,
        "unit": "",
    },

    "voltage_thd": {
        "label": "Voltage THD",
        "warning": 5.0,
        "critical": 8.0,
        "direction": "high",
        "weight": 25,
        "unit": "%",
    },

    "current_thd": {
        "label": "Current THD",
        "warning": 8.0,
        "critical": 15.0,
        "direction": "high",
        "weight": 20,
        "unit": "%",
    },

    "voltage_unbalance": {
        "label": "Voltage Unbalance",
        "warning": 2.0,
        "critical": 3.0,
        "direction": "high",
        "weight": 20,
        "unit": "%",
    },

    "current_unbalance": {
        "label": "Current Unbalance",
        "warning": 10.0,
        "critical": 20.0,
        "direction": "high",
        "weight": 10,
        "unit": "%",
    },
}