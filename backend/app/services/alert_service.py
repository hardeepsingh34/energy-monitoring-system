from datetime import datetime, timezone
from uuid import UUID

from sqlalchemy import select, func, text
from sqlalchemy.dialects.postgresql import insert

from app.database import AsyncSessionLocal

from app.models.device import Device
from app.models.alert import Alert
from app.models.alert_rule import AlertRule
from app.models.alert_event import AlertEvent
import math

class AlertService:

    @staticmethod
    def utc_now():

        return datetime.now(timezone.utc)


    @staticmethod
    def serialize_datetime(value):

        if value is None:
            return None

        if value.tzinfo is None:
            raise ValueError(
                "Expected timezone-aware datetime"
            )

        return value.astimezone(
            timezone.utc
        ).isoformat()
    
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
                AlertService.serialize_datetime(
                    alert.triggered_at
                )
            ),

            "acknowledged_at": (
                AlertService.serialize_datetime(
                    alert.acknowledged_at
                )
            ),

            "cleared_at": (
                AlertService.serialize_datetime(
                    alert.cleared_at
                )
            ),
        }

    @staticmethod
    def serialize_rule(rule, device):

        return {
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

            "hysteresis": rule.hysteresis,

            "updated_at": (
                AlertService.serialize_datetime(
                    rule.updated_at
                )
            ),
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

            return [
                self.serialize_rule(rule, device)

                for rule, device in result.all()
            ]
    
    async def lock_current_rule(
        self,
        session,
        cached_rule,
    ):

        rule_id = UUID(
            cached_rule["rule_id"]
        )

        query = (
            select(AlertRule)
            .where(
                AlertRule.rule_id == rule_id
            )
            .with_for_update()
        )

        result = await session.execute(query)

        current_rule = result.scalar_one_or_none()

        # Rule may have been deleted.

        if current_rule is None:
            return None

        # Rule may have been disabled.

        if not current_rule.enabled:
            return None

        device = await session.get(
            Device,
            current_rule.device_id,
            with_for_update=True,
        )

        if device is None or not device.enabled:
            return None

        current_configuration = self.serialize_rule(
            current_rule,
            device,
        )

        # Compare complete configuration,
        # including its revision timestamp.

        if current_configuration != cached_rule:
            return None

        return current_rule, device

    async def create_alert(self, rule, value, unit):

        if (isinstance(value, bool)
                or not isinstance(value, (int, float))
                or not math.isfinite(value)):
            return None

        async with AsyncSessionLocal() as session:

            async with session.begin():

                locked = await self.lock_current_rule(session, rule)
                if locked is None:
                    return None

                current_rule, device = locked
                rule_id = current_rule.rule_id
                device_id = current_rule.device_id

                if current_rule.condition == "above":
                    triggered = value > current_rule.threshold
                elif current_rule.condition == "below":
                    triggered = value < current_rule.threshold
                else:
                    return None
                if not triggered:
                    return None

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
                            text("status = 'active'")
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
                                "threshold": rule["threshold"],
                                "condition": rule["condition"],
                                "rule_revision": rule["updated_at"]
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

                    alert_id = result.scalar_one_or_none()
                    if alert_id is None:
                        return None

                alert = await session.get(Alert, alert_id)

                device = await session.get(
                    Device, device_id
                )

                return self.serialize(alert, device)

    async def clear_alert(self, alert_id, value, rule):

        # Reject invalid measurements.
        if (
            isinstance(value, bool)
            or not isinstance(value, (int, float))
            or not math.isfinite(value)
        ):
            return False

        async with AsyncSessionLocal() as session:

            async with session.begin():

                # Lock and validate the current rule.
                locked = await self.lock_current_rule(
                    session,
                    rule,
                )

                if locked is None:
                    return False

                current_rule, device = locked

                threshold = current_rule.threshold
                hysteresis = current_rule.hysteresis

                # Validate recovery using the current
                # database configuration.
                if current_rule.condition == "above":

                    recovered = (
                        value <= threshold - hysteresis
                    )

                elif current_rule.condition == "below":

                    recovered = (
                        value >= threshold + hysteresis
                    )

                else:
                    return False

                if not recovered:
                    return False

                # Lock the alert record.
                alert = await session.get(
                    Alert,
                    UUID(alert_id),
                    with_for_update=True,
                )

                if alert is None:
                    return False

                # Ensure alert belongs to this rule
                # and meter.
                if (
                    alert.rule_id != current_rule.rule_id
                    or alert.device_id != device.device_id
                ):
                    return False

                # Idempotent recovery.
                if alert.status == "cleared":
                    return True

                if alert.status != "active":
                    return False

                alert.status = "cleared"

                alert.current_value = value

                alert.data_quality = "good"

                alert.cleared_at = self.utc_now()

                session.add(
                    AlertEvent(
                        alert_id=alert.alert_id,
                        event_type="cleared",
                        performed_by="system",
                        value=value,
                        details={
                            "reason": "threshold_recovered",
                            "threshold": threshold,
                            "hysteresis": hysteresis,
                            "condition": current_rule.condition,
                            "rule_revision": (
                                current_rule.updated_at.isoformat()
                            ),
                        },
                    )
                )

                return True
            
    async def acknowledge_alert(
            self,
            alert_id: str,
            *,
            user_id: int,
            username: str,
        ):

        # Validate authenticated identity.

        if (
            isinstance(user_id, bool)
            or not isinstance(user_id, int)
            or user_id <= 0
        ):
            raise ValueError("Invalid authenticated user ID")

        if (
            not isinstance(username, str)
            or not username.strip()
            or len(username) > 50
        ):
            raise ValueError("Invalid authenticated username")

        # Validate alert UUID.

        try:

            alert_uuid = UUID(str(alert_id))

        except (ValueError, TypeError):

            return None

        async with AsyncSessionLocal() as session:

            async with session.begin():

                # Lock alert to prevent simultaneous
                # acknowledgement by multiple users.

                alert = await session.get(
                    Alert,
                    alert_uuid,
                    with_for_update=True,
                )

                if alert is None:

                    return None

                # Only record the first acknowledgement.

                if not alert.acknowledged:

                    acknowledged_at = self.utc_now()

                    alert.acknowledged = True

                    alert.acknowledged_by = username

                    alert.acknowledged_at = acknowledged_at

                    session.add(
                        AlertEvent(
                            alert_id=alert.alert_id,

                            event_type="acknowledged",

                            event_at=acknowledged_at,

                            performed_by=username,

                            details={
                                "source": "dashboard",

                                "authenticated": True,

                                "user_id": user_id,

                                "username": username,

                                "alert_status": alert.status,

                                "acknowledged_at": (
                                    acknowledged_at.isoformat()
                                ),
                            },
                        )
                    )

                device = await session.get(
                    Device,
                    alert.device_id,
                )

                await session.flush()

                await session.refresh(alert)

                return self.serialize(
                    alert,
                    device,
                )
            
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