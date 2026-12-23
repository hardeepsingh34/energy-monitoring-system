import asyncio
import sys

from getpass import getpass

from sqlalchemy import select

from app.database import (
    AsyncSessionLocal,
    close_db
)

from app.models.user import User
from app.models.role import Role

from app.core.security import hash_password


async def create_test_user():

    username = "test_operator"
    email = "test_operator@example.com"

    password = getpass("Enter test user password: ")

    confirm_password = getpass(
        "Confirm password: "
    )

    if password != confirm_password:

        print("Passwords do not match.")

        return

    if not 15 <= len(password) <= 128:

        print(
            "Password must contain "
            "15 to 128 characters."
        )

        return

    async with AsyncSessionLocal() as db:

        try:

            result = await db.execute(
                select(Role)
                .where(Role.name == "user")
            )

            role = result.scalar_one_or_none()

            if role is None:

                print("User role does not exist.")

                return

            result = await db.execute(
                select(User)
                .where(
                    (User.username == username)
                    | (User.email == email)
                )
            )

            if result.scalars().first() is not None:

                print(
                    "Test username or email already exists."
                )

                return

            user = User(
                username=username,
                email=email,
                full_name="Test Operator",
                password_hash=hash_password(password),
                role_id=role.id,
                is_active=True,
                is_locked=False,
                failed_login_attempts=0
            )

            db.add(user)

            await db.commit()

            print("Test user created successfully!")
            print(f"Username: {username}")
            print("Role: user")

        except Exception:

            await db.rollback()

            raise


async def main():

    try:

        await create_test_user()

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