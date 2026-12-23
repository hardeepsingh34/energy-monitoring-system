class Permissions:

    # Dashboard
    DASHBOARD_VIEW = "dashboard.view"

    # Meter management
    METER_VIEW = "meter.view"
    METER_DISCOVER = "meter.discover"
    METER_REGISTER = "meter.register"
    METER_UPDATE = "meter.update"
    METER_DELETE = "meter.delete"

    # Historical data
    HISTORY_VIEW = "history.view"

    # Reports
    REPORT_VIEW = "report.view"
    REPORT_EXPORT = "report.export"

    # Single line diagram
    SLD_VIEW = "sld.view"
    SLD_CREATE = "sld.create"
    SLD_UPDATE = "sld.update"
    SLD_DELETE = "sld.delete"

    # Analytics
    ANALYTICS_VIEW = "analytics.view"

    # Alarms
    ALARM_VIEW = "alarm.view"
    ALARM_CONFIGURE = "alarm.configure"

    # User management
    USER_VIEW = "user.view"
    USER_CREATE = "user.create"
    USER_UPDATE = "user.update"
    USER_DISABLE = "user.disable"

    # System settings
    SETTINGS_VIEW = "settings.view"
    SETTINGS_UPDATE = "settings.update"

    # Audit logs
    AUDIT_VIEW = "audit.view"


ALL_PERMISSIONS = frozenset(
    value
    for name, value in vars(Permissions).items()
    if name.isupper() and isinstance(value, str)
)