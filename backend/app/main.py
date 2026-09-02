from fastapi import FastAPI

from app.config import settings
from app.database import engine
from app.models import Base
from app.routes import health

# Import model modules here (once they exist) so their tables are
# registered on Base before create_all() runs, e.g.:
#   from app.models import note  # noqa: F401
Base.metadata.create_all(bind=engine)

app = FastAPI(title=settings.app_name)

app.include_router(health.router)
