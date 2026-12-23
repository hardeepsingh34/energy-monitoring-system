import asyncio
import sys

from app.database import init_db, close_db


async def main():

    try:
        await init_db()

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