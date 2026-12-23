import math

from datetime import datetime, timezone

from fastapi import HTTPException
from sqlalchemy import select, func, update, or_
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload
from starlette.concurrency import run_in_threadpool

from app.models.user import User
from app.models.role import Role
from app.models.refresh_token import RefreshToken

from app.core.security import hash_password

from app.schemas.user import (
    UserCreate,
    UserUpdate,
    UserRoleUpdate,
    UserPasswordReset,
)


class UserService:

    @staticmethod
    def serialize_user(user: User) -> dict:

        return {
            "id": user.id,
            "username": user.username,
            "email": user.email,
            "full_name": user.full_name,
            "role": user.role.name,
            "is_active": user.is_active,
            "is_locked": user.is_locked,
            "failed_login_attempts": user.failed_login_attempts,
            "locked_until": user.locked_until,
            "last_login": user.last_login,
            "created_at": user.created_at,
            "updated_at": user.updated_at,
        }

    @staticmethod
    async def find_user(
        db: AsyncSession,
        user_id: int,
        lock: bool = False,
    ) -> User:

        statement = (
            select(User)
            .options(
                selectinload(User.role)
                .selectinload(Role.permissions)
            )
            .where(User.id == user_id)
            .execution_options(populate_existing=True)
        )

        if lock:
            statement = statement.with_for_update()

        result = await db.execute(statement)

        user = result.scalar_one_or_none()

        if user is None:
            raise HTTPException(
                status_code=404,
                detail="User not found",
            )

        return user

    @staticmethod
    async def find_role(
        db: AsyncSession,
        role_name: str,
    ) -> Role:

        result = await db.execute(
            select(Role).where(Role.name == role_name)
        )

        role = result.scalar_one_or_none()

        if role is None:
            raise HTTPException(
                status_code=404,
                detail="Role not found",
            )

        return role

    @staticmethod
    async def lock_management(
        db: AsyncSession,
        actor_id: int,
    ):

        # Serialize administrator management operations.
        result = await db.execute(
            select(Role)
            .where(Role.name == "admin")
            .with_for_update()
        )

        if result.scalar_one_or_none() is None:
            raise HTTPException(
                status_code=500,
                detail="Administrator role unavailable",
            )

        actor = await UserService.find_user(
            db, actor_id, lock=True
        )

        if (
            not actor.is_active
            or actor.is_locked
            or actor.role.name != "admin"
            or (
                actor.locked_until is not None
                and actor.locked_until
                > datetime.now(timezone.utc)
            )
        ):
            raise HTTPException(
                status_code=403,
                detail="Administrator access required",
            )

    @staticmethod
    async def protect_last_admin(
        db: AsyncSession,
        user: User,
    ):

        if user.role.name != "admin":
            return

        result = await db.execute(
            select(func.count(User.id))
            .join(Role, User.role_id == Role.id)
            .where(
                Role.name == "admin",
                User.id != user.id,
                User.is_active.is_(True),
                User.is_locked.is_(False),
                or_(
                    User.locked_until.is_(None),
                    User.locked_until
                    <= datetime.now(timezone.utc),
                ),
            )
        )

        remaining_admins = result.scalar_one()

        if remaining_admins == 0:
            raise HTTPException(
                status_code=409,
                detail=(
                    "Cannot remove access from "
                    "the last available administrator"
                ),
            )

    @staticmethod
    async def commit_changes(db: AsyncSession):

        try:
            await db.commit()

        except IntegrityError:
            await db.rollback()

            raise HTTPException(
                status_code=409,
                detail="Account data conflicts with an existing record",
            ) from None




    @staticmethod
    async def get_users(
        db: AsyncSession,
        page: int = 1,
        page_size: int = 20,
        search: str | None = None,
        role: str | None = None,
        is_active: bool | None = None,
    ) -> dict:

        if page < 1 or not 1 <= page_size <= 100:
            raise HTTPException(
                status_code=422,
                detail="Invalid pagination parameters",
            )

        conditions = []

        if search and search.strip():

            term = search.strip()

            conditions.append(
                or_(
                    User.username.icontains(
                        term, autoescape=True
                    ),
                    User.email.icontains(
                        term, autoescape=True
                    ),
                    User.full_name.icontains(
                        term, autoescape=True
                    ),
                )
            )

        if role is not None:
            conditions.append(Role.name == role)

        if is_active is not None:
            conditions.append(
                User.is_active == is_active
            )

        count_result = await db.execute(
            select(func.count(User.id))
            .join(Role, User.role_id == Role.id)
            .where(*conditions)
        )

        total = count_result.scalar_one()

        result = await db.execute(
            select(User)
            .join(Role, User.role_id == Role.id)
            .options(selectinload(User.role))
            .where(*conditions)
            .order_by(User.id.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        )

        users = result.scalars().all()

        return {
            "users": [
                UserService.serialize_user(user)
                for user in users
            ],
            "total": total,
            "page": page,
            "page_size": page_size,
            "total_pages": math.ceil(
                total / page_size
            ),
        }

    @staticmethod
    async def get_user(
        db: AsyncSession,
        user_id: int,
    ) -> dict:

        user = await UserService.find_user(
            db, user_id
        )

        result = await db.execute(
            select(
                func.count(
                    func.distinct(
                        RefreshToken.session_id
                    )
                )
            ).where(
                RefreshToken.user_id == user_id,
                RefreshToken.is_revoked.is_(False),
                RefreshToken.expires_at
                > datetime.now(timezone.utc),
            )
        )

        data = UserService.serialize_user(user)

        data["permissions"] = sorted(
            permission.name
            for permission in user.role.permissions
        )

        data["active_sessions"] = result.scalar_one()

        return data

    @staticmethod
    async def get_roles(
        db: AsyncSession,
    ) -> list[dict]:

        result = await db.execute(
            select(Role)
            .options(
                selectinload(Role.permissions)
            )
            .order_by(Role.id)
        )

        roles = result.scalars().all()

        return [
            {
                "id": role.id,
                "name": role.name,
                "description": role.description,
                "permission_count": len(
                    role.permissions
                ),
            }
            for role in roles
        ]




    @staticmethod
    async def create_user(
        db: AsyncSession,
        data: UserCreate,
        actor_id: int,
    ) -> dict:

        password_hash = await run_in_threadpool(
            hash_password,
            data.password.get_secret_value(),
        )

        await UserService.lock_management(
            db, actor_id
        )

        result = await db.execute(
            select(User.id)
            .where(
                or_(
                    User.username == data.username,
                    func.lower(User.email)
                    == str(data.email).lower(),
                )
            )
            .limit(1)
        )

        if result.scalar_one_or_none() is not None:
            raise HTTPException(
                status_code=409,
                detail="Username or email already exists",
            )

        role = await UserService.find_role(
            db, data.role
        )

        user = User(
            username=data.username,
            email=str(data.email).lower(),
            full_name=data.full_name,
            password_hash=password_hash,
            role_id=role.id,
            is_active=True,
            is_locked=False,
            failed_login_attempts=0,
            locked_until=None,
        )

        db.add(user)

        await UserService.commit_changes(db)

        return await UserService.get_user(
            db, user.id
        )

    @staticmethod
    async def update_user(
        db: AsyncSession,
        user_id: int,
        data: UserUpdate,
        actor_id: int,
    ) -> dict:

        await UserService.lock_management(
            db, actor_id
        )

        user = await UserService.find_user(
            db, user_id, lock=True
        )

        updates = data.model_dump(
            exclude_unset=True
        )

        if "email" in updates:

            email = str(updates["email"]).lower()

            result = await db.execute(
                select(User.id)
                .where(
                    func.lower(User.email) == email,
                    User.id != user_id,
                )
                .limit(1)
            )

            if result.scalar_one_or_none() is not None:
                raise HTTPException(
                    status_code=409,
                    detail="Email already exists",
                )

            user.email = email

        if "full_name" in updates:
            user.full_name = updates["full_name"]

        await UserService.commit_changes(db)

        return await UserService.get_user(
            db, user_id
        )





    @staticmethod
    async def revoke_user_sessions(
        db: AsyncSession,
        user_id: int,
    ) -> int:

        now = datetime.now(timezone.utc)

        result = await db.execute(
            select(
                func.count(
                    func.distinct(
                        RefreshToken.session_id
                    )
                )
            ).where(
                RefreshToken.user_id == user_id,
                RefreshToken.is_revoked.is_(False),
                RefreshToken.expires_at > now,
            )
        )

        session_count = result.scalar_one()

        await db.execute(
            update(RefreshToken)
            .where(
                RefreshToken.user_id == user_id,
                RefreshToken.is_revoked.is_(False),
            )
            .values(
                is_revoked=True,
                revoked_at=now,
            )
        )

        return session_count

    @staticmethod
    async def revoke_sessions(
        db: AsyncSession,
        user_id: int,
        actor_id: int,
    ) -> dict:

        await UserService.lock_management(
            db, actor_id
        )

        await UserService.find_user(
            db, user_id, lock=True
        )

        revoked = (
            await UserService.revoke_user_sessions(
                db, user_id
            )
        )

        await UserService.commit_changes(db)

        return {
            "success": True,
            "message": "User sessions revoked",
            "user_id": user_id,
            "revoked_sessions": revoked,
        }





    @staticmethod
    async def change_role(
        db: AsyncSession,
        user_id: int,
        data: UserRoleUpdate,
        actor_id: int,
    ) -> dict:

        await UserService.lock_management(
            db, actor_id
        )

        user = await UserService.find_user(
            db, user_id, lock=True
        )

        if user.role.name == data.role:

            return {
                "success": True,
                "message": "User already has this role",
                "user_id": user_id,
                "revoked_sessions": 0,
            }

        if user_id == actor_id:
            raise HTTPException(
                status_code=409,
                detail="Cannot change your own role",
            )

        if user.role.name == "admin":
            await UserService.protect_last_admin(
                db, user
            )

        new_role = await UserService.find_role(
            db, data.role
        )

        user.role_id = new_role.id

        revoked = (
            await UserService.revoke_user_sessions(
                db, user_id
            )
        )

        await UserService.commit_changes(db)

        return {
            "success": True,
            "message": "User role updated successfully",
            "user_id": user_id,
            "revoked_sessions": revoked,
        }






    @staticmethod
    async def disable_user(
        db: AsyncSession,
        user_id: int,
        actor_id: int,
    ) -> dict:

        await UserService.lock_management(
            db, actor_id
        )

        user = await UserService.find_user(
            db, user_id, lock=True
        )

        if user_id == actor_id:
            raise HTTPException(
                status_code=409,
                detail="Cannot disable your own account",
            )

        if user.is_active:
            await UserService.protect_last_admin(
                db, user
            )

        user.is_active = False

        revoked = (
            await UserService.revoke_user_sessions(
                db, user_id
            )
        )

        await UserService.commit_changes(db)

        return {
            "success": True,
            "message": "User account disabled",
            "user_id": user_id,
            "revoked_sessions": revoked,
        }

    @staticmethod
    async def enable_user(
        db: AsyncSession,
        user_id: int,
        actor_id: int,
    ) -> dict:

        await UserService.lock_management(
            db, actor_id
        )

        user = await UserService.find_user(
            db, user_id, lock=True
        )

        user.is_active = True

        await UserService.commit_changes(db)

        return {
            "success": True,
            "message": "User account enabled",
            "user_id": user_id,
            "revoked_sessions": 0,
        }

    @staticmethod
    async def lock_user(
        db: AsyncSession,
        user_id: int,
        actor_id: int,
    ) -> dict:

        await UserService.lock_management(
            db, actor_id
        )

        user = await UserService.find_user(
            db, user_id, lock=True
        )

        if user_id == actor_id:
            raise HTTPException(
                status_code=409,
                detail="Cannot lock your own account",
            )

        if not user.is_locked:
            await UserService.protect_last_admin(
                db, user
            )

        user.is_locked = True

        revoked = (
            await UserService.revoke_user_sessions(
                db, user_id
            )
        )

        await UserService.commit_changes(db)

        return {
            "success": True,
            "message": "User account locked",
            "user_id": user_id,
            "revoked_sessions": revoked,
        }

    @staticmethod
    async def unlock_user(
        db: AsyncSession,
        user_id: int,
        actor_id: int,
    ) -> dict:

        await UserService.lock_management(
            db, actor_id
        )

        user = await UserService.find_user(
            db, user_id, lock=True
        )

        user.is_locked = False
        user.failed_login_attempts = 0
        user.locked_until = None

        await UserService.commit_changes(db)

        return {
            "success": True,
            "message": "User account unlocked",
            "user_id": user_id,
            "revoked_sessions": 0,
        }




    @staticmethod
    async def reset_password(
        db: AsyncSession,
        user_id: int,
        data: UserPasswordReset,
        actor_id: int,
    ) -> dict:

        new_password_hash = await run_in_threadpool(
            hash_password,
            data.new_password.get_secret_value(),
        )

        await UserService.lock_management(
            db, actor_id
        )

        user = await UserService.find_user(
            db, user_id, lock=True
        )

        user.password_hash = new_password_hash

        user.failed_login_attempts = 0
        user.locked_until = None

        revoked = (
            await UserService.revoke_user_sessions(
                db, user_id
            )
        )

        await UserService.commit_changes(db)

        return {
            "success": True,
            "message": "Password reset successfully",
            "user_id": user_id,
            "revoked_sessions": revoked,
        }




    