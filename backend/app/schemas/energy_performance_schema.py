
from datetime import date

from pydantic import BaseModel, Field


class ProductionInput(BaseModel):

    production_date: date

    production_mt: float = Field(
        ge=0,
        allow_inf_nan=False,
    )

    remarks: str | None = Field(
        default=None,
        max_length=500,
    )


class EnergyBaselineInput(BaseModel):

    effective_from: date

    baseline_kwh_per_mt: float = Field(
        gt=0,
        allow_inf_nan=False,
    )

    remarks: str | None = Field(
        default=None,
        max_length=500,
    )
