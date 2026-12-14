from sqlalchemy import URL, text

from sqlalchemy.ext.asyncio import (
    create_async_engine,
    async_sessionmaker,
    AsyncSession
)

from sqlalchemy.orm import DeclarativeBase

from app.config import settings


DATABASE_URL = URL.create(

    drivername="postgresql+psycopg",

    username=settings.DB_USER,

    password=settings.DB_PASSWORD,

    host=settings.DB_HOST,

    port=settings.DB_PORT,

    database=settings.DB_NAME
)


engine = create_async_engine(

    DATABASE_URL,

    pool_size=5,

    max_overflow=10,

    pool_pre_ping=True,

    pool_recycle=1800,

    echo=False
)


AsyncSessionLocal = async_sessionmaker(

    bind=engine,

    class_=AsyncSession,

    autoflush=False,

    expire_on_commit=False
)


class Base(DeclarativeBase):

    pass


async def get_db():

    async with AsyncSessionLocal() as session:

        yield session


async def test_connection():

    async with engine.connect() as connection:

        result = await connection.execute(
            text(
                "SELECT current_database(), current_user"
            )
        )

        database, username = result.one()

        return {
            "connected": True,
            "database": database,
            "username": username
        }


async def close_db():

    await engine.dispose()

async def init_db():

    import app.models

    async with engine.begin() as connection:

        await connection.run_sync(
            Base.metadata.create_all
        )

    print("Database tables initialized successfully!")   