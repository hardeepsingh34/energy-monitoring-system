from pydantic import BaseModel, Field


class PowerQualityRankingRequest(BaseModel):

    meter_ids: list[str] | None = Field(
        default=None,
        max_length=2000,
    )

    limit: int = Field(
        default=10,
        ge=1,
        le=2000,
    )

    include_normal: bool = True

    include_unavailable: bool = False