from datetime import datetime, timezone
from uuid import UUID

from sqlalchemy import select, func
from sqlalchemy.dialects.postgresql import insert

from app.database import AsyncSessionLocal

from app.models.device import Device
from app.models.alert import Alert
from app.models.alert_rule import AlertRule
from app.models.alert_event import AlertEvent


class AlertService:

    @staticmethod
    def utc_now():

        return datetime.now(timezone.utc)

    @staticmethod
    def serialize(alert, device):

        return {
            "alert_id": str(alert.alert_id),

            "rule_id": str(alert.rule_id),

            "database_device_id": str(alert.device_id),

            "device_id": (
                f"{device.ip_address}:"
                f"{device.port}:"
                f"{device.unit_id}"
            ),

            "device_name": device.device_name,

            "ip_address": str(device.ip_address),

            "port": device.port,

            "parameter": alert.parameter,

            "alert_name": alert.alert_name,

            "message": alert.message,

            "severity": alert.severity,

            "trigger_value": alert.trigger_value,

            "current_value": alert.current_value,

            "threshold": alert.threshold,

            "unit": alert.unit,

            "data_quality": alert.data_quality,

            "status": alert.status,

            "acknowledged": alert.acknowledged,

            "acknowledged_by": alert.acknowledged_by,

            "triggered_at": (
                alert.triggered_at.isoformat()
            ),

            "acknowledged_at": (
                alert.acknowledged_at.isoformat()
                if alert.acknowledged_at else None
            ),

            "cleared_at": (
                alert.cleared_at.isoformat()
                if alert.cleared_at else None
            )
        }

    async def get_rules(self):

        async with AsyncSessionLocal() as session:

            query = (
                select(AlertRule, Device)
                .join(
                    Device,
                    AlertRule.device_id == Device.device_id
                )
                .where(
                    AlertRule.enabled.is_(True),
                    Device.enabled.is_(True)
                )
            )

            result = await session.execute(query)

            rules = []

            for rule, device in result.all():

                rules.append({
                    "rule_id": str(rule.rule_id),

                    "database_device_id": str(
                        device.device_id
                    ),

                    "device_id": (
                        f"{device.ip_address}:"
                        f"{device.port}:"
                        f"{device.unit_id}"
                    ),

                    "rule_name": rule.rule_name,

                    "parameter": rule.parameter,

                    "condition": rule.condition,

                    "threshold": rule.threshold,

                    "severity": rule.severity,

                    "activation_delay": rule.activation_delay,

                    "recovery_delay": rule.recovery_delay,

                    "hysteresis": rule.hysteresis
                })

            return rules

    async def create_alert(self, rule, value, unit):

        async with AsyncSessionLocal() as session:

            async with session.begin():

                rule_id = UUID(rule["rule_id"])

                device_id = UUID(
                    rule["database_device_id"]
                )

                statement = insert(Alert).values(

                    rule_id=rule_id,

                    device_id=device_id,

                    alert_name=rule["rule_name"],

                    parameter=rule["parameter"],

                    message=(
                        f'{rule["parameter"]} is '
                        f'{rule["condition"]} '
                        f'{rule["threshold"]} {unit}'
                    ),

                    severity=rule["severity"],

                    trigger_value=value,

                    current_value=value,

                    threshold=rule["threshold"],

                    unit=unit,

                    data_quality="good",

                    status="active",

                    acknowledged=False,

                    triggered_at=self.utc_now()
                )

                statement = (
                    statement.on_conflict_do_nothing(
                        index_elements=[
                            Alert.device_id,
                            Alert.rule_id
                        ],
                        index_where=(
                            Alert.status == "active"
                        )
                    )
                    .returning(Alert.alert_id)
                )

                result = await session.execute(statement)

                alert_id = result.scalar_one_or_none()

                if alert_id is not None:

                    session.add(
                        AlertEvent(
                            alert_id=alert_id,
                            event_type="triggered",
                            value=value,
                            performed_by="system",
                            details={
                                "threshold": rule["threshold"]
                            }
                        )
                    )

                else:

                    query = select(Alert.alert_id).where(
                        Alert.rule_id == rule_id,
                        Alert.device_id == device_id,
                        Alert.status == "active"
                    )

                    result = await session.execute(query)

                    alert_id = result.scalar_one()

                alert = await session.get(Alert, alert_id)

                device = await session.get(
                    Device, device_id
                )

                return self.serialize(alert, device)

    async def clear_alert(self, alert_id, value):

        async with AsyncSessionLocal() as session:

            async with session.begin():

                alert = await session.get(
                    Alert,
                    UUID(alert_id),
                    with_for_update=True
                )

                if alert is None:
                    return False

                if alert.status == "cleared":
                    return True

                alert.status = "cleared"

                alert.current_value = value

                alert.data_quality = "good"

                alert.cleared_at = self.utc_now()

                session.add(
                    AlertEvent(
                        alert_id=alert.alert_id,
                        event_type="cleared",
                        performed_by="system",
                        value=value
                    )
                )

                return True

    async def acknowledge_alert(self, alert_id):

        try:

            alert_uuid = UUID(alert_id)

        except ValueError:

            return None

        async with AsyncSessionLocal() as session:

            async with session.begin():

                alert = await session.get(
                    Alert,
                    alert_uuid,
                    with_for_update=True
                )

                if alert is None:
                    return None

                if not alert.acknowledged:

                    alert.acknowledged = True

                    alert.acknowledged_at = self.utc_now()

                    # Temporary until authentication
                    # is enforced on alert routes.
                    alert.acknowledged_by = None

                    session.add(
                        AlertEvent(
                            alert_id=alert.alert_id,
                            event_type="acknowledged",
                            details={
                                "source": "dashboard",
                                "authenticated": False
                            }
                        )
                    )

                device = await session.get(
                    Device,
                    alert.device_id
                )

                return self.serialize(alert, device)

    async def get_active_alerts(self):

        async with AsyncSessionLocal() as session:

            query = (
                select(Alert, Device)
                .join(
                    Device,
                    Alert.device_id == Device.device_id
                )
                .where(Alert.status == "active")
                .order_by(Alert.triggered_at.desc())
            )

            result = await session.execute(query)

            return [
                self.serialize(alert, device)
                for alert, device in result.all()
            ]

    async def get_history(self, limit=500):

        async with AsyncSessionLocal() as session:

            query = (
                select(Alert, Device)
                .join(
                    Device,
                    Alert.device_id == Device.device_id
                )
                .order_by(Alert.triggered_at.desc())
                .limit(limit)
            )

            result = await session.execute(query)

            return [
                self.serialize(alert, device)
                for alert, device in result.all()
            ]

    async def get_summary(self):

        async with AsyncSessionLocal() as session:

            query = select(

                func.count(Alert.alert_id).label(
                    "total_history"
                ),

                func.count(Alert.alert_id).filter(
                    Alert.status == "active"
                ).label("total_active"),

                func.count(Alert.alert_id).filter(
                    Alert.status == "active",
                    Alert.severity == "critical"
                ).label("critical"),

                func.count(Alert.alert_id).filter(
                    Alert.status == "active",
                    Alert.severity == "warning"
                ).label("warning"),

                func.count(Alert.alert_id).filter(
                    Alert.status == "active",
                    Alert.acknowledged.is_(False)
                ).label("unacknowledged")
            )

            result = await session.execute(query)

            return dict(result.mappings().one())