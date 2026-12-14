from uuid import uuid4
from sqlalchemy import String, Integer, ForeignKey, UniqueConstraint, ForeignKeyConstraint, DateTime, func
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import Mapped, mapped_column
from app.database import Base


class MeterHierarchy(Base):
    __tablename__ = 'meter_hierarchies'
    hierarchy_id: Mapped[object] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    hierarchy_name: Mapped[str] = mapped_column(String(150), nullable=False)
    revision: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    updated_at = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())


class MeterHierarchyNode(Base):
    __tablename__ = 'meter_hierarchy_nodes'
    __table_args__ = (
        UniqueConstraint('hierarchy_id', 'node_id'),
        UniqueConstraint('hierarchy_id', 'device_id'),
        ForeignKeyConstraint(['hierarchy_id', 'parent_id'], ['meter_hierarchy_nodes.hierarchy_id', 'meter_hierarchy_nodes.node_id'], deferrable=True, initially='DEFERRED'),
    )
    node_id: Mapped[object] = mapped_column(UUID(as_uuid=True), primary_key=True)
    hierarchy_id = mapped_column(UUID(as_uuid=True), ForeignKey('meter_hierarchies.hierarchy_id', ondelete='CASCADE'), nullable=False, index=True)
    parent_id = mapped_column(UUID(as_uuid=True), nullable=True)
    device_id = mapped_column(UUID(as_uuid=True), ForeignKey('devices.device_id'), nullable=False)
    node_name = mapped_column(String(150), nullable=False)
    display_order = mapped_column(Integer, nullable=False, default=0)


class MeterHierarchyRevision(Base):
    __tablename__ = 'meter_hierarchy_revisions'
    hierarchy_id = mapped_column(UUID(as_uuid=True), ForeignKey('meter_hierarchies.hierarchy_id', ondelete='CASCADE'), primary_key=True)
    revision = mapped_column(Integer, primary_key=True)
    configuration = mapped_column(JSONB, nullable=False)
    created_at = mapped_column(DateTime(timezone=True), server_default=func.now())
