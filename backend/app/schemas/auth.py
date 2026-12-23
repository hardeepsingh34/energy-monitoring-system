from typing import Literal

from pydantic import BaseModel, Field


# ==========================================
# LOGIN REQUEST
# ==========================================

class LoginRequest(BaseModel):

    username: str = Field(
        min_length=1,
        max_length=50
    )

    password: str = Field(
        min_length=1,
        max_length=128
    )


# ==========================================
# TOKEN RESPONSE
# ==========================================

class TokenResponse(BaseModel):

    access_token: str

    token_type: Literal["bearer"] = "bearer"

    expires_in: int


# ==========================================
# CURRENT USER RESPONSE
# ==========================================

class CurrentUserResponse(BaseModel):

    id: int

    username: str

    email: str

    full_name: str

    role: str

    permissions: list[str]

    is_active: bool


# ==========================================
# GENERAL MESSAGE RESPONSE
# ==========================================

class MessageResponse(BaseModel):

    message: str