import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.config import settings
from app.database import engine
from app.models import Base
from app.models import access_token, attachment, note, user  # noqa: F401 - registers tables on Base
from app.routes import admin, attachments, auth, health, notes, users

logger = logging.getLogger("app")


@asynccontextmanager
async def lifespan(app: FastAPI):
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield


app = FastAPI(title=settings.app_name, lifespan=lifespan)

# allow_credentials=True + allow_origins=["*"] is not just insecure, it's
# spec-forbidden — browsers refuse to honor a wildcard origin on a
# credentialed request at all. An explicit single origin is the only
# combination that works with this app's cookie-based sessions anyway.
app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.frontend_origin],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(health.router)
app.include_router(auth.router, prefix="/auth", tags=["auth"])
app.include_router(users.router, tags=["users"])
app.include_router(notes.router)
app.include_router(attachments.router)
app.include_router(admin.router)


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    # Only genuinely unexpected exceptions land here — FastAPI dispatches
    # HTTPException (404s, 401s, 429s, ...) and RequestValidationError
    # (422s) to their own specific handlers first, so those keep their
    # real, useful detail. This is exclusively for bugs: something we
    # didn't anticipate and didn't wrap in our own HTTPException.
    logger.exception("Unhandled exception on %s %s", request.method, request.url.path)
    return JSONResponse(
        status_code=500,
        content={"detail": "Something went wrong. Please try again later."},
    )
