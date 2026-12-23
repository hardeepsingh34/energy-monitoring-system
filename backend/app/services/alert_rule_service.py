
import math

from uuid import UUID

from fastapi import HTTPException

from sqlalchemy import select, func
from sqlalchemy.exc import IntegrityError

from pydantic import ValidationError

from app.database import AsyncSessionLocal

from app.models.device import Device
from app.models.alert import Alert
from app.models.alert_rule import AlertRule

from app.schemas.alert_rule import (
    AlertRuleCreate,
    AlertRuleUpdate,
    AlertRuleResponse,
    AlertRuleListResponse,
    AlertRuleActionResponse,
)
from app.services.alert_parameter_service import (
    AlertParameterService,
)

class AlertRuleService:

    # ==========================================
    # RULE CONFIGURATION FIELDS
    # ==========================================
    def __init__(self, driver_registry=None):

        self.parameter_service = (

            AlertParameterService(driver_registry)

            if driver_registry is not None

            else None
        )

    def validate_supported_parameter(
        self,
        device,
        parameter,
    ):

        if self.parameter_service is None:

            raise HTTPException(
                status_code=503,
                detail="Driver registry is not initialized",
            )

        return self.parameter_service.validate_parameter(

            device,

            parameter,
    )

    CONFIGURATION_FIELDS = (
        "rule_name",
        "parameter",
        "condition",
        "threshold",
        "severity",
        "activation_delay",
        "recovery_delay",
        "hysteresis",
        "enabled",
    )


    # ==========================================
    # SERIALIZE RULE
    # ==========================================

    @staticmethod
    def serialize_rule(rule, device):

        return AlertRuleResponse(

            rule_id=rule.rule_id,

            device_id=rule.device_id,

            device_name=device.device_name,

            device_enabled=device.enabled,

            rule_name=rule.rule_name,

            parameter=rule.parameter,

            condition=rule.condition,

            threshold=rule.threshold,

            severity=rule.severity,

            activation_delay=rule.activation_delay,

            recovery_delay=rule.recovery_delay,

            hysteresis=rule.hysteresis,

            enabled=rule.enabled,

            created_at=rule.created_at,

            updated_at=rule.updated_at,
        )


    # ==========================================
    # VALIDATE DEVICE
    # ==========================================

    @staticmethod
    async def validate_device(
        session,
        device_id: UUID,
        require_enabled: bool = False,
    ):

        device = await session.get(
            Device,
            device_id,
        )

        if device is None:

            raise HTTPException(
                status_code=404,
                detail="Meter not found",
            )

        if require_enabled and not device.enabled:

            raise HTTPException(
                status_code=409,
                detail=(
                    "Cannot enable an alert rule "
                    "for a disabled meter"
                ),
            )

        return device


    # ==========================================
    # FIND RULE
    # ==========================================

    @staticmethod
    async def find_rule(
        session,
        rule_id: UUID,
        lock: bool = False,
    ):

        query = select(AlertRule).where(
            AlertRule.rule_id == rule_id
        )

        if lock:

            query = query.with_for_update()

        result = await session.execute(query)

        rule = result.scalar_one_or_none()

        if rule is None:

            raise HTTPException(
                status_code=404,
                detail="Alert rule not found",
            )

        return rule


    # ==========================================
    # CHECK ACTIVE ALERTS
    # ==========================================

    @staticmethod
    async def has_active_alerts(
        session,
        rule_id: UUID,
    ):

        query = select(
            func.count(Alert.alert_id)
        ).where(

            Alert.rule_id == rule_id,

            Alert.status == "active",
        )

        result = await session.execute(query)

        return result.scalar_one() > 0


    # ==========================================
    # CHECK HISTORICAL ALERTS
    # ==========================================

    @staticmethod
    async def has_alert_history(
        session,
        rule_id: UUID,
    ):

        query = select(
            func.count(Alert.alert_id)
        ).where(
            Alert.rule_id == rule_id
        )

        result = await session.execute(query)

        return result.scalar_one() > 0


    # ==========================================
    # PROTECT ACTIVE ALERTS
    # ==========================================

    async def ensure_no_active_alerts(
        self,
        session,
        rule_id: UUID,
    ):

        active = await self.has_active_alerts(
            session,
            rule_id,
        )

        if active:

            raise HTTPException(
                status_code=409,
                detail=(
                    "This rule has an active alert. "
                    "Wait for the alert to recover "
                    "before modifying the rule."
                ),
            )


    # ==========================================
    # GET ALL RULES
    # ==========================================

    async def get_rules(
        self,
        device_id: UUID | None = None,
        enabled: bool | None = None,
    ):

        async with AsyncSessionLocal() as session:

            query = (

                select(AlertRule, Device)

                .join(
                    Device,
                    AlertRule.device_id == Device.device_id,
                )

                .order_by(
                    AlertRule.created_at.desc()
                )
            )

            if device_id is not None:

                query = query.where(
                    AlertRule.device_id == device_id
                )

            if enabled is not None:

                query = query.where(
                    AlertRule.enabled.is_(enabled)
                )

            result = await session.execute(query)

            rules = [

                self.serialize_rule(rule, device)

                for rule, device in result.all()
            ]

            enabled_count = sum(
                rule.enabled for rule in rules
            )

            return AlertRuleListResponse(

                total_rules=len(rules),

                enabled_rules=enabled_count,

                disabled_rules=(
                    len(rules) - enabled_count
                ),

                rules=rules,
            )


    # ==========================================
    # GET SINGLE RULE
    # ==========================================

    async def get_rule(
        self,
        rule_id: UUID,
    ):

        async with AsyncSessionLocal() as session:

            rule = await self.find_rule(
                session,
                rule_id,
            )

            device = await self.validate_device(
                session,
                rule.device_id,
            )

            return self.serialize_rule(
                rule,
                device,
            )


    # ==========================================
    # CREATE RULE
    # ==========================================

    async def create_rule(
        self,
        payload: AlertRuleCreate,
    ):

        async with AsyncSessionLocal() as session:

            try:

                async with session.begin():

                    device = await self.validate_device(

                        session,

                        payload.device_id,

                        require_enabled=payload.enabled,
                    )
                    self.validate_supported_parameter(

                        device,

                        payload.parameter,
                    )

                    values = {

                        field: getattr(payload, field)

                        for field in self.CONFIGURATION_FIELDS
                    }

                    rule = AlertRule(

                        device_id=payload.device_id,

                        **values,
                    )

                    session.add(rule)

                    await session.flush()

                    await session.refresh(rule)

                    response = self.serialize_rule(
                        rule,
                        device,
                    )

                return response

            except IntegrityError as error:

                raise HTTPException(
                    status_code=409,
                    detail="Unable to create alert rule",
                ) from error


    # ==========================================
    # UPDATE RULE
    # ==========================================

    async def update_rule(
        self,
        rule_id: UUID,
        payload: AlertRuleUpdate,
    ):

        async with AsyncSessionLocal() as session:

            try:

                async with session.begin():

                    rule = await self.find_rule(

                        session,

                        rule_id,

                        lock=True,
                    )

                    await self.ensure_no_active_alerts(
                        session,
                        rule_id,
                    )

                    if rule.enabled:

                        raise HTTPException(
                            status_code=409,
                            detail=(
                                "Disable the rule before "
                                "editing its configuration"
                            ),
                        )

                    device = await self.validate_device(
                        session,
                        rule.device_id,
                    )

                    changes = payload.model_dump(
                        exclude_unset=True
                    )

                    current_values = {

                        field: getattr(rule, field)

                        for field in self.CONFIGURATION_FIELDS
                    }

                    merged_values = {

                        **current_values,

                        **changes,

                        "device_id": rule.device_id,
                    }

                    # Validate the complete rule after
                    # applying the requested changes.

                    try:

                        validated = (
                            AlertRuleCreate.model_validate(
                                merged_values
                            )
                        )

                    except ValidationError as error:

                        raise HTTPException(
                            status_code=422,
                            detail=(
                                "Invalid combined "
                                "rule configuration"
                            ),
                        ) from error

                    self.validate_supported_parameter(

                        device,

                        validated.parameter,
                    )

                    for field in changes:

                        setattr(
                            rule,
                            field,
                            getattr(validated, field),
                        )

                    await session.flush()

                    await session.refresh(rule)

                    response = self.serialize_rule(
                        rule,
                        device,
                    )

                return response

            except IntegrityError as error:

                raise HTTPException(
                    status_code=409,
                    detail="Unable to update alert rule",
                ) from error


    # ==========================================
    # ENABLE / DISABLE RULE
    # ==========================================

    async def set_rule_status(
        self,
        rule_id: UUID,
        enabled: bool,
    ):

        async with AsyncSessionLocal() as session:

            async with session.begin():

                rule = await self.find_rule(

                    session,

                    rule_id,

                    lock=True,
                )

                device = await self.validate_device(

                    session,

                    rule.device_id,

                    require_enabled=enabled,
                )

                # Return the existing state if no
                # change is required.

                if rule.enabled == enabled:

                    return self.serialize_rule(
                        rule,
                        device,
                    )

                if not enabled:

                    await self.ensure_no_active_alerts(
                        session,
                        rule_id,
                    )

                if enabled:

                    values = {

                        field: getattr(rule, field)

                        for field in self.CONFIGURATION_FIELDS
                    }
                    self.validate_supported_parameter(

                        device,

                        rule.parameter,
                    )

                    values["enabled"] = True

                    values["device_id"] = rule.device_id

                    try:

                        AlertRuleCreate.model_validate(
                            values
                        )

                    except ValidationError as error:

                        raise HTTPException(
                            status_code=422,
                            detail=(
                                "Rule configuration "
                                "is invalid"
                            ),
                        ) from error

                rule.enabled = enabled

                await session.flush()

                await session.refresh(rule)

                response = self.serialize_rule(
                    rule,
                    device,
                )

            return response


    # ==========================================
    # DELETE RULE
    # ==========================================

    async def delete_rule(
        self,
        rule_id: UUID,
    ):

        async with AsyncSessionLocal() as session:

            try:

                async with session.begin():

                    rule = await self.find_rule(

                        session,

                        rule_id,

                        lock=True,
                    )

                    if rule.enabled:

                        raise HTTPException(
                            status_code=409,
                            detail=(
                                "Disable the rule "
                                "before deleting it"
                            ),
                        )

                    has_history = (
                        await self.has_alert_history(
                            session,
                            rule_id,
                        )
                    )

                    if has_history:

                        raise HTTPException(
                            status_code=409,
                            detail=(
                                "This rule has alert history "
                                "and cannot be deleted. "
                                "Keep the rule disabled."
                            ),
                        )

                    await session.delete(rule)

                    await session.flush()

                return AlertRuleActionResponse(

                    message="Alert rule deleted successfully",

                    rule_id=rule_id,
                )

            except IntegrityError as error:

                raise HTTPException(
                    status_code=409,
                    detail=(
                        "Cannot delete a rule "
                        "referenced by existing records"
                    ),
                ) from error
