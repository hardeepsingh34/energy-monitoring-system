from uuid import UUID
from fastapi import APIRouter
from app.schemas.hierarchy_schema import HierarchyInput, HierarchyUpdate
from app.services.hierarchy_service import HierarchyService

router = APIRouter(prefix='/api/hierarchies', tags=['Meter Hierarchy'])

@router.get('')
async def list_hierarchies():
    return await HierarchyService.list_all()

@router.get('/{hierarchy_id}')
async def get_hierarchy(hierarchy_id: UUID):
    return await HierarchyService.get(hierarchy_id)

@router.post('', status_code=201)
async def create_hierarchy(payload: HierarchyInput):
    return await HierarchyService.save(payload)

@router.put('/{hierarchy_id}')
async def update_hierarchy(hierarchy_id: UUID, payload: HierarchyUpdate):
    return await HierarchyService.save(payload, hierarchy_id)
