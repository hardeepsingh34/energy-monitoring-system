from uuid import UUID

from fastapi import APIRouter, Depends

from app.schemas.hierarchy_schema import (
    HierarchyInput,
    HierarchyUpdate
)

from app.services.hierarchy_service import (
    HierarchyService
)

from app.models.user import User

from app.core.permissions import require_permissions

from app.core.permission_constants import Permissions


router = APIRouter(
    prefix="/api/hierarchies",
    tags=["Meter Hierarchy"]
)


# ==========================================
# LIST ALL HIERARCHIES
# Permission: sld.view
# ==========================================

@router.get("")
async def list_hierarchies(

    current_user: User = Depends(
        require_permissions(
            Permissions.SLD_VIEW
        )
    )

):

    return await HierarchyService.list_all()


# ==========================================
# GET INDIVIDUAL HIERARCHY
# Permission: sld.view
# ==========================================

@router.get("/{hierarchy_id}")
async def get_hierarchy(

    hierarchy_id: UUID,

    current_user: User = Depends(
        require_permissions(
            Permissions.SLD_VIEW
        )
    )

):

    return await HierarchyService.get(
        hierarchy_id
    )


# ==========================================
# CREATE HIERARCHY
# Permission: sld.create
# ==========================================

@router.post("", status_code=201)
async def create_hierarchy(

    payload: HierarchyInput,

    current_user: User = Depends(
        require_permissions(
            Permissions.SLD_CREATE
        )
    )

):

    return await HierarchyService.save(
        payload
    )


# ==========================================
# UPDATE HIERARCHY
# Permission: sld.update
# ==========================================

@router.put("/{hierarchy_id}")
async def update_hierarchy(

    hierarchy_id: UUID,

    payload: HierarchyUpdate,

    current_user: User = Depends(
        require_permissions(
            Permissions.SLD_UPDATE
        )
    )

):

    return await HierarchyService.save(
        payload,
        hierarchy_id
    )