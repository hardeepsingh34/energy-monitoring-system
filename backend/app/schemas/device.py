from ipaddress import IPv4Address

from pydantic import BaseModel, Field


class ManualDeviceRegistration(BaseModel):

    ip_address: IPv4Address

    port: int = Field(
        default=502,
        ge=1,
        le=65535
    )

    unit_id: int = Field(
        default=1,
        ge=1,
        le=247
    )

    manufacturer: str = Field(
        min_length=1,
        max_length=100
    )

    model_name: str = Field(
        min_length=1,
        max_length=100
    )