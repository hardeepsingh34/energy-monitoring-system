from uuid import UUID

from pydantic import BaseModel, Field


class GroupAnalyticsRequest(BaseModel):

    hierarchy_id: UUID

    root_node_id: UUID | None = None

    top_limit: int = Field(
        default=10,
        ge=1,
        le=100,
    )