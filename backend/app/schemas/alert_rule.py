
import math

from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    FiniteFloat,
    field_validator,
    model_validator,
    computed_field,
)


# ==========================================
# SUPPORTED RULE TYPES
# ==========================================

AlertCondition = Literal[
    "above",
    "below",
]

AlertSeverity = Literal[
    "warning",
    "critical",
]


# ==========================================
# COMMON RULE CONFIGURATION
# ==========================================

class AlertRuleBase(BaseModel):

    model_config = ConfigDict(
        extra="forbid",
        str_strip_whitespace=True,
    )

    rule_name: str = Field(
        min_length=1,
        max_length=150,
    )

    parameter: str = Field(
        min_length=1,
        max_length=100,
        pattern=r"^[a-zA-Z0-9_]+$",
    )

    condition: AlertCondition

    threshold: FiniteFloat

    severity: AlertSeverity = "warning"

    activation_delay: FiniteFloat = Field(
        default=5,
        ge=0,
        le=86400,
    )

    recovery_delay: FiniteFloat = Field(
        default=5,
        ge=0,
        le=86400,
    )

    hysteresis: FiniteFloat = Field(
        default=0,
        ge=0,
    )

    enabled: bool = Field(
        default=False,
        strict=True,
    )


    # ======================================
    # VALIDATE NUMERIC VALUES
    # ======================================

    @field_validator(
        "threshold",
        "activation_delay",
        "recovery_delay",
        "hysteresis",
        mode="before",
    )
    @classmethod
    def reject_boolean_values(cls, value):

        if isinstance(value, bool):

            raise ValueError(
                "Boolean values are not valid measurements"
            )

        return value


    # ======================================
    # CALCULATE RECOVERY THRESHOLD
    # ======================================

    @property
    def recovery_threshold(self) -> float:

        if self.condition == "above":

            return self.threshold - self.hysteresis

        return self.threshold + self.hysteresis


    # ======================================
    # VALIDATE COMPLETE CONFIGURATION
    # ======================================

    @model_validator(mode="after")
    def validate_recovery_threshold(self):

        if not math.isfinite(
            self.recovery_threshold
        ):

            raise ValueError(
                "Calculated recovery threshold must be finite"
            )

        return self


# ==========================================
# CREATE RULE
# ==========================================

class AlertRuleCreate(AlertRuleBase):

    device_id: UUID


# ==========================================
# UPDATE RULE
# ==========================================

class AlertRuleUpdate(BaseModel):

    model_config = ConfigDict(
        extra="forbid",
        str_strip_whitespace=True,
    )

    rule_name: str | None = Field(
        default=None,
        min_length=1,
        max_length=150,
    )

    parameter: str | None = Field(
        default=None,
        min_length=1,
        max_length=100,
        pattern=r"^[a-zA-Z0-9_]+$",
    )

    condition: AlertCondition | None = None

    threshold: FiniteFloat | None = None

    severity: AlertSeverity | None = None

    activation_delay: FiniteFloat | None = Field(
        default=None,
        ge=0,
        le=86400,
    )

    recovery_delay: FiniteFloat | None = Field(
        default=None,
        ge=0,
        le=86400,
    )

    hysteresis: FiniteFloat | None = Field(
        default=None,
        ge=0,
    )


    @field_validator(
        "threshold",
        "activation_delay",
        "recovery_delay",
        "hysteresis",
        mode="before",
    )
    @classmethod
    def reject_boolean_values(cls, value):

        if isinstance(value, bool):

            raise ValueError(
                "Boolean values are not valid measurements"
            )

        return value


    @model_validator(mode="after")
    def validate_update(self):

        if not self.model_fields_set:

            raise ValueError(
                "At least one field must be provided"
            )

        for field in self.model_fields_set:

            if getattr(self, field) is None:

                raise ValueError(
                    f"{field} cannot be null"
                )

        return self


# ==========================================
# ENABLE / DISABLE RULE
# ==========================================

class AlertRuleStatusUpdate(BaseModel):

    model_config = ConfigDict(
        extra="forbid",
    )

    enabled: bool = Field(
        strict=True,
    )


# ==========================================
# RULE RESPONSE
# ==========================================

class AlertRuleResponse(AlertRuleBase):

    model_config = ConfigDict(
        from_attributes=True,
    )

    rule_id: UUID

    device_id: UUID

    device_name: str

    device_enabled: bool

    created_at: datetime

    updated_at: datetime


    @computed_field
    @property
    def recovery_threshold(self) -> float:

        return super().recovery_threshold


# ==========================================
# RULE LIST RESPONSE
# ==========================================

class AlertRuleListResponse(BaseModel):

    success: bool = True

    total_rules: int

    enabled_rules: int

    disabled_rules: int

    rules: list[AlertRuleResponse]


# ==========================================
# RULE ACTION RESPONSE
# ==========================================

class AlertRuleActionResponse(BaseModel):

    success: bool = True

    message: str

    rule_id: UUID
