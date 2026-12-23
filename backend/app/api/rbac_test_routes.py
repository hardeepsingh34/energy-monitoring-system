from fastapi import APIRouter, Depends

from app.models.user import User

from app.core.auth_dependencies import get_current_user

from app.core.permissions import (
    require_permissions,
    require_any_permission,
    require_role
)

from app.core.permission_constants import Permissions


router = APIRouter(
    prefix="/api/rbac-test",
    tags=["RBAC Testing"]
)


# ==========================================
# AUTHENTICATED USERS
# ==========================================

@router.get("/authenticated")
async def authenticated_test(
    current_user: User = Depends(
        get_current_user
    )
):

    return {
        "success": True,
        "username": current_user.username,
        "role": current_user.role.name
    }


# ==========================================
# DASHBOARD PERMISSION
# ==========================================

@router.get("/dashboard")
async def dashboard_test(
    current_user: User = Depends(
        require_permissions(
            Permissions.DASHBOARD_VIEW
        )
    )
):

    return {
        "success": True,
        "message": "Dashboard access granted",
        "username": current_user.username
    }


# ==========================================
# METER DELETE PERMISSION
# ==========================================

@router.get("/meter-delete")
async def meter_delete_test(
    current_user: User = Depends(
        require_permissions(
            Permissions.METER_DELETE
        )
    )
):

    return {
        "success": True,
        "message": "Meter delete permission granted",
        "username": current_user.username
    }


# ==========================================
# MULTIPLE REQUIRED PERMISSIONS
# ==========================================

@router.get("/multiple-permissions")
async def multiple_permissions_test(
    current_user: User = Depends(
        require_permissions(
            Permissions.METER_VIEW,
            Permissions.METER_REGISTER
        )
    )
):

    return {
        "success": True,
        "message": "All required permissions granted"
    }


# ==========================================
# ANY PERMISSION
# ==========================================

@router.get("/any-permission")
async def any_permission_test(
    current_user: User = Depends(
        require_any_permission(
            Permissions.METER_REGISTER,
            Permissions.METER_VIEW
        )
    )
):

    return {
        "success": True,
        "message": "At least one permission granted"
    }


# ==========================================
# ADMIN ROLE
# ==========================================

@router.get("/admin")
async def admin_test(
    current_user: User = Depends(
        require_role("admin")
    )
):

    return {
        "success": True,
        "message": "Administrator access granted"
    }