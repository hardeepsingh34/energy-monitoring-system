
from datetime import date
from uuid import UUID

from pydantic import BaseModel, Field


class ShiftProductionInput(BaseModel):

    shift_id: UUID

    shift_date: date

    production_mt: float = Field(
        ge=0,
        allow_inf_nan=False,
    )

    remarks: str | None = Field(
        default=None,
        max_length=500,
    )
