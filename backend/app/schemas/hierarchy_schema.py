from uuid import UUID
from pydantic import BaseModel, Field, ConfigDict


class HierarchyNodeInput(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra='forbid')
    node_id: UUID
    parent_id: UUID | None = None
    device_id: UUID
    node_name: str = Field(min_length=1, max_length=150)
    display_order: int = Field(default=0, ge=0)


class HierarchyInput(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra='forbid')
    hierarchy_name: str = Field(min_length=1, max_length=150)
    nodes: list[HierarchyNodeInput] = Field(min_length=1, max_length=2000)


class HierarchyUpdate(HierarchyInput):
    expected_revision: int = Field(ge=1)
