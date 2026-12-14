from fastapi import HTTPException
from sqlalchemy import select, delete
from app.database import AsyncSessionLocal
from app.models.device import Device
from app.models.meter_hierarchy import MeterHierarchy, MeterHierarchyNode, MeterHierarchyRevision


def validate_tree(nodes):
    by_id = {n.node_id: n for n in nodes}
    if len(by_id) != len(nodes) or len({n.device_id for n in nodes}) != len(nodes):
        raise HTTPException(422, 'Duplicate node or physical meter')
    roots = [n for n in nodes if n.parent_id is None]
    if len(roots) != 1:
        raise HTTPException(422, 'Exactly one main meter is required')
    children = {key: [] for key in by_id}
    for n in nodes:
        if n.parent_id is not None:
            if n.parent_id not in by_id:
                raise HTTPException(422, 'Parent must exist in this hierarchy')
            children[n.parent_id].append(n.node_id)
    visited = set()
    stack = [roots[0].node_id]
    while stack:
        key = stack.pop()
        if key in visited:
            raise HTTPException(422, 'Circular relationship')
        visited.add(key)
        stack.extend(children[key])
    if len(visited) != len(nodes):
        raise HTTPException(422, 'Disconnected or circular branch')


class HierarchyService:
    @staticmethod
    async def list_all():
        async with AsyncSessionLocal() as session:
            rows = (await session.scalars(select(MeterHierarchy).order_by(MeterHierarchy.hierarchy_name))).all()
            return [{'hierarchy_id': str(r.hierarchy_id), 'hierarchy_name': r.hierarchy_name, 'revision': r.revision} for r in rows]

    @staticmethod
    async def get(hierarchy_id):
        async with AsyncSessionLocal() as session:
            h = await session.get(MeterHierarchy, hierarchy_id)
            if h is None:
                raise HTTPException(404, 'Hierarchy not found')
            # Read immutable revision, avoiding mixed topology during concurrent edits.
            rev = await session.get(MeterHierarchyRevision, (hierarchy_id, h.revision))
            return rev.configuration

    @staticmethod
    async def save(payload, hierarchy_id=None):
        validate_tree(payload.nodes)
        async with AsyncSessionLocal() as session:
            async with session.begin():
                if hierarchy_id is None:
                    h = MeterHierarchy(hierarchy_name=payload.hierarchy_name, revision=1)
                    session.add(h)
                    await session.flush()
                else:
                    h = await session.scalar(select(MeterHierarchy).where(MeterHierarchy.hierarchy_id == hierarchy_id).with_for_update())
                    if h is None:
                        raise HTTPException(404, 'Hierarchy not found')
                    if h.revision != payload.expected_revision:
                        raise HTTPException(409, 'Configuration changed; reload before saving')
                    h.revision += 1
                    h.hierarchy_name = payload.hierarchy_name
                ids = {n.device_id for n in payload.nodes}
                available = set((await session.scalars(select(Device.device_id).where(Device.device_id.in_(ids), Device.enabled.is_(True)))).all())
                if available != ids:
                    raise HTTPException(422, 'All assigned meters must be registered and enabled')
                node_ids = [n.node_id for n in payload.nodes]
                conflict = await session.scalar(select(MeterHierarchyNode.node_id).where(MeterHierarchyNode.node_id.in_(node_ids), MeterHierarchyNode.hierarchy_id != h.hierarchy_id).limit(1))
                if conflict is not None:
                    raise HTTPException(409, 'Node ID belongs to another hierarchy')
                await session.execute(delete(MeterHierarchyNode).where(MeterHierarchyNode.hierarchy_id == h.hierarchy_id))
                session.add_all([MeterHierarchyNode(hierarchy_id=h.hierarchy_id, **n.model_dump()) for n in payload.nodes])
                config = {'hierarchy_id': str(h.hierarchy_id), 'hierarchy_name': h.hierarchy_name, 'revision': h.revision, 'nodes': [n.model_dump(mode='json') for n in payload.nodes]}
                session.add(MeterHierarchyRevision(hierarchy_id=h.hierarchy_id, revision=h.revision, configuration=config))
            return config
