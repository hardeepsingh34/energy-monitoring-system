from getpass import getpass

from sqlalchemy import select

from app.database import SessionLocal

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


def seed_security():

    with SessionLocal() as db:

        try:

            # Create permissions

            permissions = {}

            for name, description in PERMISSIONS.items():

                permission = db.scalar(
                    select(Permission).where(
                        Permission.name == name
                    )
                )

                if permission is None:

                    permission = Permission(
                        name=name,
                        description=description
                    )

                    db.add(permission)

                permissions[name] = permission

            db.flush()

            # Create admin role

            admin_role = db.scalar(
                select(Role).where(
                    Role.name == "admin"
                )
            )

            if admin_role is None:

                admin_role = Role(
                    name="admin",
                    description="System administrator"
                )

                db.add(admin_role)

            # Create user role

            user_role = db.scalar(
                select(Role).where(
                    Role.name == "user"
                )
            )

            if user_role is None:

                user_role = Role(
                    name="user",
                    description="Monitoring user"
                )

                db.add(user_role)

            # Assign permissions

            admin_role.permissions = list(
                permissions.values()
            )

            user_role.permissions = [
                permissions[name]
                for name in sorted(USER_PERMISSIONS)
            ]

            db.flush()

            # Check if an active admin exists

            existing_admin = db.scalar(
                select(User).where(
                    User.role_id == admin_role.id,
                    User.is_active.is_(True),
                    User.is_locked.is_(False)
                ).limit(1)
            )

            if existing_admin is None:

                print("\nCreate initial administrator")

                username = input(
                    "Admin username: "
                ).strip().lower()

                email = input(
                    "Admin email: "
                ).strip().lower()

                full_name = input(
                    "Full name: "
                ).strip()

                password = getpass(
                    "Admin password: "
                )

                confirm_password = getpass(
                    "Confirm password: "
                )

                if not all([
                    username, email, full_name
                ]):
                    raise ValueError(
                        "Account fields cannot be empty."
                    )

                if len(password) < 15:
                    raise ValueError(
                        "Password must contain at least "
                        "15 characters."
                    )

                if password != confirm_password:
                    raise ValueError(
                        "Passwords do not match."
                    )

                admin = User(
                    username=username,
                    email=email,
                    full_name=full_name,
                    password_hash=hash_password(password),
                    role_id=admin_role.id,
                    is_active=True
                )

                db.add(admin)

                print("Administrator prepared.")

            else:
                print("Administrator already exists.")

            db.commit()

            print("Security setup completed.")

        except Exception:

            db.rollback()
            raise

import asyncio


if __name__ == "__main__":
    asyncio.run(
        seed_security(),
        loop_factory=asyncio.SelectorEventLoop
    )