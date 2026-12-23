from sqlalchemy import Column, Integer, String, Text
from sqlalchemy.orm import relationship

from app.database import Base


class Role(Base):
    __tablename__ = "roles"

    id = Column(
        Integer,
        primary_key=True,
        autoincrement=True
    )

    name = Column(
        String(50),
        unique=True,
        nullable=False
    )

    description = Column(Text, nullable=True)

    users = relationship(
        "User",
        back_populates="role"
    )

    permissions = relationship(
        "Permission",
        secondary="role_permissions",
        back_populates="roles"
    )