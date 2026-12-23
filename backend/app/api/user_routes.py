
from typing import Annotated

from fastapi import (
    APIRouter,
    Depends,
    Path,
    Query,
    Response,
    status,
)

from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models.user import User

from app.core.permissions import (
    require_permissions,
    require_role,
)

from app.core.permission_constants import Permissions

from app.services.user_service import UserService

from app.schemas.user import (
    RoleName,
    UserCreate,
    UserUpdate,
    UserRoleUpdate,
    UserPasswordReset,
    UserDetailResponse,
    UserListResponse,
    UserActionResponse,
    SessionRevokeResponse,
    RoleResponse,
)


# ==========================================================
# ROUTER CONFIGURATION
# ==========================================================

router = APIRouter(
    prefix="/api/users",
    tags=["User Management"],
    dependencies=[
        Depends(require_role("admin"))
    ],
)


# ==========================================================
# COMMON DEPENDENCIES
# ==========================================================

DatabaseSession = Annotated[
    AsyncSession,
    Depends(get_db),
]

UserID = Annotated[
    int,
    Path(gt=0),
]

ViewUserPermission = Annotated[
    User,
    Depends(
        require_permissions(Permissions.USER_VIEW)
    ),
]

CreateUserPermission = Annotated[
    User,
    Depends(
        require_permissions(Permissions.USER_CREATE)
    ),
]

UpdateUserPermission = Annotated[
    User,
    Depends(
        require_permissions(Permissions.USER_UPDATE)
    ),
]

DisableUserPermission = Annotated[
    User,
    Depends(
        require_permissions(Permissions.USER_DISABLE)
    ),
]


# ==========================================================
# DISABLE RESPONSE CACHING
# ==========================================================

def disable_cache(response: Response):

    response.headers["Cache-Control"] = "no-store"
    response.headers["Pragma"] = "no-cache"


# ==========================================================
# GET ALL USERS
# ==========================================================

@router.get(
    "",
    response_model=UserListResponse,
)
async def get_users(
    response: Response,
    db: DatabaseSession,
    current_user: ViewUserPermission,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    search: str | None = Query(
        default=None,
        max_length=100,
    ),
    role: RoleName | None = Query(default=None),
    is_active: bool | None = Query(default=None),
):

    disable_cache(response)

    return await UserService.get_users(
        db=db,
        page=page,
        page_size=page_size,
        search=search,
        role=role,
        is_active=is_active,
    )


# ==========================================================
# GET AVAILABLE ROLES
# Must be declared before /{user_id}
# ==========================================================

@router.get(
    "/roles",
    response_model=list[RoleResponse],
)
async def get_roles(
    response: Response,
    db: DatabaseSession,
    current_user: ViewUserPermission,
):

    disable_cache(response)

    return await UserService.get_roles(db)


# ==========================================================
# GET SINGLE USER
# ==========================================================

@router.get(
    "/{user_id}",
    response_model=UserDetailResponse,
)
async def get_user(
    user_id: UserID,
    response: Response,
    db: DatabaseSession,
    current_user: ViewUserPermission,
):

    disable_cache(response)

    return await UserService.get_user(
        db=db,
        user_id=user_id,
    )


# ==========================================================
# CREATE USER
# ==========================================================

@router.post(
    "",
    response_model=UserDetailResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_user(
    data: UserCreate,
    response: Response,
    db: DatabaseSession,
    current_user: CreateUserPermission,
):

    disable_cache(response)

    return await UserService.create_user(
        db=db,
        data=data,
        actor_id=current_user.id,
    )


# ==========================================================
# UPDATE USER PROFILE
# ==========================================================

@router.patch(
    "/{user_id}",
    response_model=UserDetailResponse,
)
async def update_user(
    user_id: UserID,
    data: UserUpdate,
    response: Response,
    db: DatabaseSession,
    current_user: UpdateUserPermission,
):

    disable_cache(response)

    return await UserService.update_user(
        db=db,
        user_id=user_id,
        data=data,
        actor_id=current_user.id,
    )


# ==========================================================
# CHANGE USER ROLE
# ==========================================================

@router.patch(
    "/{user_id}/role",
    response_model=UserActionResponse,
)
async def change_role(
    user_id: UserID,
    data: UserRoleUpdate,
    response: Response,
    db: DatabaseSession,
    current_user: UpdateUserPermission,
):

    disable_cache(response)

    return await UserService.change_role(
        db=db,
        user_id=user_id,
        data=data,
        actor_id=current_user.id,
    )


# ==========================================================
# DISABLE USER
# ==========================================================

@router.post(
    "/{user_id}/disable",
    response_model=UserActionResponse,
)
async def disable_user(
    user_id: UserID,
    response: Response,
    db: DatabaseSession,
    current_user: DisableUserPermission,
):

    disable_cache(response)

    return await UserService.disable_user(
        db=db,
        user_id=user_id,
        actor_id=current_user.id,
    )


# ==========================================================
# ENABLE USER
# ==========================================================

@router.post(
    "/{user_id}/enable",
    response_model=UserActionResponse,
)
async def enable_user(
    user_id: UserID,
    response: Response,
    db: DatabaseSession,
    current_user: DisableUserPermission,
):

    disable_cache(response)

    return await UserService.enable_user(
        db=db,
        user_id=user_id,
        actor_id=current_user.id,
    )


# ==========================================================
# LOCK USER
# ==========================================================

@router.post(
    "/{user_id}/lock",
    response_model=UserActionResponse,
)
async def lock_user(
    user_id: UserID,
    response: Response,
    db: DatabaseSession,
    current_user: DisableUserPermission,
):

    disable_cache(response)

    return await UserService.lock_user(
        db=db,
        user_id=user_id,
        actor_id=current_user.id,
    )


# ==========================================================
# UNLOCK USER
# ==========================================================

@router.post(
    "/{user_id}/unlock",
    response_model=UserActionResponse,
)
async def unlock_user(
    user_id: UserID,
    response: Response,
    db: DatabaseSession,
    current_user: DisableUserPermission,
):

    disable_cache(response)

    return await UserService.unlock_user(
        db=db,
        user_id=user_id,
        actor_id=current_user.id,
    )


# ==========================================================
# RESET USER PASSWORD
# ==========================================================

@router.post(
    "/{user_id}/reset-password",
    response_model=UserActionResponse,
)
async def reset_password(
    user_id: UserID,
    data: UserPasswordReset,
    response: Response,
    db: DatabaseSession,
    current_user: UpdateUserPermission,
):

    disable_cache(response)

    return await UserService.reset_password(
        db=db,
        user_id=user_id,
        data=data,
        actor_id=current_user.id,
    )


# ==========================================================
# REVOKE ALL USER SESSIONS
# ==========================================================

@router.post(
    "/{user_id}/revoke-sessions",
    response_model=SessionRevokeResponse,
)
async def revoke_sessions(
    user_id: UserID,
    response: Response,
    db: DatabaseSession,
    current_user: UpdateUserPermission,
):

    disable_cache(response)

    return await UserService.revoke_sessions(
        db=db,
        user_id=user_id,
        actor_id=current_user.id,
    )
