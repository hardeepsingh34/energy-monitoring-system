
from datetime import date, time

from pydantic import (
    BaseModel,
    Field,
    field_validator,
)


class ShiftDefinitionInput(BaseModel):

    shift_name: str = Field(
        min_length=1,
        max_length=100,
    )

    start_time: time

    end_time: time

    enabled: bool = True

    display_order: int = Field(
        default=0,
        ge=0,
    )

    @field_validator("shift_name")
    @classmethod
    def validate_name(cls, value):

        value = value.strip()

        if not value:
            raise ValueError(
                "Shift name cannot be empty"
            )

        return value

    @field_validator("start_time", "end_time")
    @classmethod
    def validate_time(cls, value):

        if value.tzinfo is not None:
            raise ValueError(
                "Use local plant time"
            )

        if value.second or value.microsecond:
            raise ValueError(
                "Shift timings must use HH:MM"
            )

        return value


class ShiftScheduleInput(BaseModel):

    name: str = Field(
        default="Plant Shift Schedule",
        min_length=1,
        max_length=100,
    )

    effective_from: date

    shifts: list[ShiftDefinitionInput] = Field(
        min_length=1,
        max_length=24,
    )
