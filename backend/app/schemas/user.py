
from datetime import datetime
from typing import Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    EmailStr,
    Field,
    SecretStr,
    field_validator,
    model_validator,
)


# ==========================================================
# ROLE TYPE
# ==========================================================

RoleName = Literal["admin", "user"]


# ==========================================================
# CREATE USER
# ==========================================================

class UserCreate(BaseModel):

    model_config = ConfigDict(extra="forbid")

    username: str = Field(
        min_length=3,
        max_length=50,
        pattern=r"^[a-zA-Z0-9_.-]+$",
    )

    email: EmailStr = Field(max_length=255)

    full_name: str = Field(
        min_length=2,
        max_length=150,
    )

    password: SecretStr = Field(
        min_length=15,
        max_length=128,
    )

    role: RoleName = "user"

    @field_validator(
        "username",
        "full_name",
        mode="before",
    )
    @classmethod
    def strip_whitespace(cls, value):
        if isinstance(value, str):
            return value.strip()

        return value


# ==========================================================
# UPDATE USER PROFILE
# ==========================================================

class UserUpdate(BaseModel):

    model_config = ConfigDict(extra="forbid")

    email: EmailStr | None = Field(
        default=None,
        max_length=255,
    )

    full_name: str | None = Field(
        default=None,
        min_length=2,
        max_length=150,
    )

    @field_validator("full_name", mode="before")
    @classmethod
    def strip_full_name(cls, value):
        if isinstance(value, str):
            return value.strip()

        return value

    @model_validator(mode="after")
    def validate_update(self):

        if not self.model_fields_set:
            raise ValueError(
                "At least one field must be provided"
            )

        for field in self.model_fields_set:
            if getattr(self, field) is None:
                raise ValueError(
                    f"{field} cannot be null"
                )

        return self


# ==========================================================
# UPDATE USER ROLE
# ==========================================================

class UserRoleUpdate(BaseModel):

    model_config = ConfigDict(extra="forbid")

    role: RoleName


# ==========================================================
# ADMINISTRATOR PASSWORD RESET
# ==========================================================

class UserPasswordReset(BaseModel):

    model_config = ConfigDict(extra="forbid")

    new_password: SecretStr = Field(
        min_length=15,
        max_length=128,
    )

    confirm_password: SecretStr = Field(
        min_length=15,
        max_length=128,
    )

    @model_validator(mode="after")
    def validate_passwords(self):

        if (
            self.new_password.get_secret_value()
            != self.confirm_password.get_secret_value()
        ):
            raise ValueError(
                "Passwords do not match"
            )

        return self


# ==========================================================
# ROLE RESPONSE
# ==========================================================

class RoleResponse(BaseModel):

    model_config = ConfigDict(from_attributes=True)

    id: int

    name: str

    description: str | None = None

    permission_count: int = 0


# ==========================================================
# USER RESPONSE
# ==========================================================

class UserResponse(BaseModel):

    model_config = ConfigDict(from_attributes=True)

    id: int

    username: str

    email: str

    full_name: str

    role: str

    is_active: bool

    is_locked: bool

    failed_login_attempts: int

    locked_until: datetime | None = None

    last_login: datetime | None = None

    created_at: datetime

    updated_at: datetime | None = None


# ==========================================================
# DETAILED USER RESPONSE
# ==========================================================

class UserDetailResponse(UserResponse):

    permissions: list[str] = Field(
        default_factory=list
    )

    active_sessions: int = Field(
        default=0,
        ge=0,
    )


# ==========================================================
# PAGINATED USER LIST
# ==========================================================

class UserListResponse(BaseModel):

    users: list[UserResponse]

    total: int = Field(ge=0)

    page: int = Field(ge=1)

    page_size: int = Field(ge=1, le=100)

    total_pages: int = Field(ge=0)


# ==========================================================
# USER MANAGEMENT ACTION RESPONSE
# ==========================================================

class UserActionResponse(BaseModel):

    success: bool = True

    message: str

    user_id: int

    revoked_sessions: int = Field(
        default=0,
        ge=0,
    )


# ==========================================================
# SESSION REVOCATION RESPONSE
# ==========================================================

class SessionRevokeResponse(BaseModel):

    success: bool = True

    message: str

    user_id: int

    revoked_sessions: int = Field(ge=0)
