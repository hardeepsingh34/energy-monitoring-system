import asyncio

from app.database import (
    test_connection,
    init_db,
    close_db
)


async def main():

    try:

        print("Connecting to PostgreSQL...")

        result = await test_connection()

        print("Connected:", result["connected"])

        print("Database:", result["database"])

        print("Username:", result["username"])

        await init_db()

        print("Database setup completed!")

    except Exception as error:

        print("Database error:", error)

        raise

    finally:

        await close_db()


if __name__ == "__main__":

    asyncio.run(
        main(),
        loop_factory=asyncio.SelectorEventLoop
    )