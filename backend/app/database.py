from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.config import settings

# check_same_thread=False is only needed for SQLite: it lets the connection
# be used across the different threads FastAPI's request handling can use.
# It's a no-op / not passed for other database backends.
connect_args = (
    {"check_same_thread": False} if settings.database_url.startswith("sqlite") else {}
)

engine = create_engine(settings.database_url, connect_args=connect_args)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def get_db():
    """FastAPI dependency: yields one DB session per request and always
    closes it afterwards, even if the request handler raises."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
