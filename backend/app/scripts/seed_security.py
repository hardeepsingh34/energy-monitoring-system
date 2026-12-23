import asyncio
import sys

from getpass import getpass

from sqlalchemy import select
from sqlalchemy.orm import selectinload
from email_validator import validate_email

from app.database import (
    AsyncSessionLocal,
    init_db,
    close_db
)

from app.models.user import User
from app.models.role import Role
from app.models.permission import Permission
from app.models.role_permission import role_permissions

from app.core.security import hash_password


PERMISSIONS = {

    "dashboard.view": "View dashboard",

    "meter.view": "View meters",
    "meter.discover": "Discover meters",
    "meter.register": "Register meters",
    "meter.update": "Update meters",
    "meter.delete": "Delete meters",

    "history.view": "View historical readings",

    "report.view": "View reports",
    "report.export": "Export reports",

    "sld.view": "View single line diagrams",
    "sld.create": "Create SLD",
    "sld.update": "Update SLD",
    "sld.delete": "Delete SLD",

    "analytics.view": "View analytics",

    "alarm.view": "View alarms",
    "alarm.configure": "Configure alarms",

    "user.view": "View users",
    "user.create": "Create users",
    "user.update": "Update users",
    "user.disable": "Disable users",

    "settings.view": "View settings",
    "settings.update": "Update settings",

    "audit.view": "View audit logs",
}


USER_PERMISSIONS = {

    "dashboard.view",
    "meter.view",
    "history.view",
    "report.view",
    "report.export",
    "sld.view",
    "analytics.view",
    "alarm.view",
}


async def seed_permissions(db):

    print("\nInitializing permissions...")

    result = await db.execute(
        select(Permission)
    )

    existing_permissions = {
        permission.name: permission
        for permission in result.scalars().all()
    }

    permissions = {}

    for name, description in PERMISSIONS.items():

        permission = existing_permissions.get(name)

        if permission is None:

            permission = Permission(
                name=name,
                description=description
            )

            db.add(permission)

            print(f"Created permission: {name}")

        permissions[name] = permission

    await db.flush()

    return permissions


async def get_or_create_role(
    db,
    name,
    description
):

    result = await db.execute(

        select(Role)

        .options(
            selectinload(Role.permissions)
        )

        .where(Role.name == name)
    )

    role = result.scalar_one_or_none()

    if role is None:

        role = Role(
            name=name,
            description=description,
            permissions=[]
        )

        db.add(role)

        await db.flush()

        print(f"Created role: {name}")

    return role


async def seed_roles(db, permissions):

    print("\nInitializing roles...")

    admin_role = await get_or_create_role(
        db,
        "admin",
        "System administrator"
    )

    user_role = await get_or_create_role(
        db,
        "user",
        "Monitoring user"
    )

    admin_role.permissions = list(
        permissions.values()
    )

    user_role.permissions = [

        permissions[name]

        for name in sorted(USER_PERMISSIONS)
    ]

    await db.flush()

    print(
        f"Admin permissions: "
        f"{len(admin_role.permissions)}"
    )

    print(
        f"User permissions: "
        f"{len(user_role.permissions)}"
    )

    return admin_role


async def create_initial_admin(db, admin_role):

    result = await db.execute(

        select(User)

        .where(
            User.role_id == admin_role.id,
            User.is_active.is_(True),
            User.is_locked.is_(False)
        )

        .limit(1)
    )

    existing_admin = result.scalar_one_or_none()

    if existing_admin is not None:

        print("\nActive administrator already exists.")

        return

    print("\nCreate initial administrator")

    username = input(
        "Admin username: "
    ).strip().lower()

    email = input(
        "Admin email: "
    ).strip()

    full_name = input(
        "Full name: "
    ).strip()

    password = getpass(
        "Admin password: "
    )

    confirm_password = getpass(
        "Confirm password: "
    )

    if not all([username, email, full_name]):

        raise ValueError(
            "All account fields are required."
        )

    if len(username) > 50 or len(full_name) > 150:

        raise ValueError(
            "Username or full name is too long."
        )

    email = validate_email(
        email,
        check_deliverability=False
    ).normalized.lower()

    if len(email) > 255:

        raise ValueError("Email is too long.")

    if len(password) < 15:

        raise ValueError(
            "Password must contain at least "
            "15 characters."
        )

    if len(password) > 128:

        raise ValueError(
            "Password cannot exceed 128 characters."
        )

    if password != confirm_password:

        raise ValueError(
            "Passwords do not match."
        )

    existing_user = await db.scalar(

        select(User)

        .where(
            (User.username == username)
            | (User.email == email)
        )

        .limit(1)
    )

    if existing_user is not None:

        raise ValueError(
            "Username or email already exists."
        )

    admin = User(

        username=username,

        email=email,

        full_name=full_name,

        password_hash=hash_password(password),

        role_id=admin_role.id,

        is_active=True,

        is_locked=False,

        failed_login_attempts=0
    )

    db.add(admin)

    await db.flush()

    print("Administrator account prepared.")


async def seed_security():

    async with AsyncSessionLocal() as db:

        try:

            permissions = await seed_permissions(db)

            admin_role = await seed_roles(
                db,
                permissions
            )

            await create_initial_admin(
                db,
                admin_role
            )

            await db.commit()

            print("\nSecurity setup completed successfully.")

        except Exception:

            await db.rollback()

            raise


async def main():

    try:

        await init_db()

        await seed_security()

    finally:

        await close_db()


if __name__ == "__main__":

    if sys.platform == "win32":

        asyncio.run(
            main(),
            loop_factory=asyncio.SelectorEventLoop
        )

    else:

        asyncio.run(main())