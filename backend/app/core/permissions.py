from fastapi import Depends, HTTPException, status

from app.models.user import User

from app.core.auth_dependencies import get_current_user

from app.core.permission_constants import ALL_PERMISSIONS


# ==========================================
# GET USER PERMISSIONS
# ==========================================

def get_user_permissions(
    user: User
) -> set[str]:

    if (
        not user.is_active
        or user.is_locked
        or user.role is None
    ):

        return set()

    return {
        permission.name
        for permission in user.role.permissions
    }


# ==========================================
# CHECK SINGLE PERMISSION
# ==========================================

def has_permission(
    user: User,
    permission: str
) -> bool:

    return permission in get_user_permissions(user)


# ==========================================
# VALIDATE PERMISSION CONFIGURATION
# ==========================================

def validate_permission_names(
    permissions: tuple[str, ...]
):

    if not permissions:

        raise ValueError(
            "At least one permission is required"
        )

    unknown_permissions = (
        set(permissions) - ALL_PERMISSIONS
    )

    if unknown_permissions:

        raise ValueError(
            f"Unknown permissions: "
            f"{sorted(unknown_permissions)}"
        )


# ==========================================
# REQUIRE ALL SPECIFIED PERMISSIONS
# ==========================================

def require_permissions(
    *required_permissions: str
):

    validate_permission_names(
        required_permissions
    )

    required = frozenset(
        required_permissions
    )

    async def permission_checker(
        current_user: User = Depends(
            get_current_user
        )
    ) -> User:

        user_permissions = get_user_permissions(
            current_user
        )

        if not required.issubset(
            user_permissions
        ):

            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Insufficient permissions"
            )

        return current_user

    return permission_checker


# ==========================================
# REQUIRE ANY SPECIFIED PERMISSION
# ==========================================

def require_any_permission(
    *required_permissions: str
):

    validate_permission_names(
        required_permissions
    )

    required = frozenset(
        required_permissions
    )

    async def permission_checker(
        current_user: User = Depends(
            get_current_user
        )
    ) -> User:

        user_permissions = get_user_permissions(
            current_user
        )

        if not required.intersection(
            user_permissions
        ):

            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Insufficient permissions"
            )

        return current_user

    return permission_checker


# ==========================================
# REQUIRE SPECIFIC ROLE
# ==========================================

def require_role(
    *allowed_roles: str
):

    if not allowed_roles:

        raise ValueError(
            "At least one role is required"
        )

    allowed = frozenset(allowed_roles)

    async def role_checker(
        current_user: User = Depends(
            get_current_user
        )
    ) -> User:

        if (
            current_user.role is None
            or current_user.role.name not in allowed
        ):

            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Insufficient role privileges"
            )

        return current_user

    return role_checker