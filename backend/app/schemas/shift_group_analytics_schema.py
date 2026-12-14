from datetime import date
from uuid import UUID

from pydantic import BaseModel, Field


class ShiftGroupAnalyticsRequest(BaseModel):

    hierarchy_id: UUID

    root_node_id: UUID | None = None

    shift_id: UUID

    shift_date: date

    top_limit: int = Field(
        default=10,
        ge=1,
        le=100,
    )