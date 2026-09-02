from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.config import settings

# fastapi-users' database adapter is async-only, so the engine has to be
# async too. SQLite's async driver is aiosqlite; swap the URL scheme so
# SQLAlchemy picks it instead of the sync pysqlite driver.
database_url = settings.database_url.replace("sqlite://", "sqlite+aiosqlite://", 1)

engine = create_async_engine(database_url)
AsyncSessionLocal = async_sessionmaker(engine, expire_on_commit=False)


async def get_db():
    """FastAPI dependency: yields one DB session per request and always
    closes it afterwards, even if the request handler raises."""
    async with AsyncSessionLocal() as session:
        yield session
