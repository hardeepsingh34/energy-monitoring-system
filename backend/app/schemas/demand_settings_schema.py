from pydantic import (
    BaseModel,
    Field,
    model_validator,
)


class DemandSettingsInput(BaseModel):

    contract_demand: float = Field(
        gt=0,
        allow_inf_nan=False,
    )

    warning_percent: float = Field(
        default=80.0,
        gt=0,
        lt=100,
        allow_inf_nan=False,
    )

    critical_percent: float = Field(
        default=95.0,
        gt=0,
        le=100,
        allow_inf_nan=False,
    )

    @model_validator(mode="after")
    def validate_thresholds(self):

        if self.warning_percent >= self.critical_percent:
            raise ValueError(
                "Critical threshold must be greater "
                "than warning threshold"
            )

        return self