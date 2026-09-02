import uuid
from typing import AsyncGenerator

from fastapi import Depends
from fastapi_users import BaseUserManager, FastAPIUsers, UUIDIDMixin
from fastapi_users.authentication import AuthenticationBackend, CookieTransport
from fastapi_users.authentication.strategy.db import DatabaseStrategy
from fastapi_users_db_sqlalchemy import SQLAlchemyUserDatabase
from fastapi_users_db_sqlalchemy.access_token import SQLAlchemyAccessTokenDatabase
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.database import get_db
from app.models.access_token import AccessToken
from app.models.user import User

# How long a session stays valid without re-logging-in. DatabaseStrategy
# checks this against the access token's created_at on every request — it
# is not baked into the token itself, so shortening it here immediately
# tightens every existing session too.
SESSION_LIFETIME_SECONDS = 60 * 60 * 24 * 7  # 7 days


async def get_user_db(session: AsyncSession = Depends(get_db)) -> AsyncGenerator:
    yield SQLAlchemyUserDatabase(session, User)


async def get_access_token_db(session: AsyncSession = Depends(get_db)) -> AsyncGenerator:
    yield SQLAlchemyAccessTokenDatabase(session, AccessToken)


class UserManager(UUIDIDMixin, BaseUserManager[User, uuid.UUID]):
    # Used to sign the one-off tokens for password-reset / email-verify
    # links (separate feature from session cookies). Reusing secret_key is
    # fine for a learning project; a production app would typically use a
    # dedicated secret so rotating one doesn't invalidate the other.
    reset_password_token_secret = settings.secret_key
    verification_token_secret = settings.secret_key


async def get_user_manager(user_db=Depends(get_user_db)) -> AsyncGenerator:
    yield UserManager(user_db)


# httponly=True (the default) keeps the session token out of
# document.cookie, so a successful XSS on this app can't read and exfiltrate
# it via JS — it can only be sent by the browser on actual HTTP requests.
#
# secure=True (outside local dev) means the browser will only ever send this
# cookie over HTTPS, so it can't be sniffed on the network or handed over
# by a MITM on plain HTTP.
#
# samesite="lax" means the cookie is withheld on cross-site requests except
# top-level navigations (clicking a link) — this blocks the classic CSRF
# pattern of another site silently POSTing to this API using the victim's
# cookie (e.g. via an auto-submitting form or fetch()).
cookie_transport = CookieTransport(
    cookie_name="session",
    cookie_max_age=SESSION_LIFETIME_SECONDS,
    cookie_secure=settings.app_env != "development",
    cookie_httponly=True,
    cookie_samesite="lax",
)


def get_database_strategy(
    access_token_db: SQLAlchemyAccessTokenDatabase = Depends(get_access_token_db),
) -> DatabaseStrategy:
    return DatabaseStrategy(access_token_db, lifetime_seconds=SESSION_LIFETIME_SECONDS)


auth_backend = AuthenticationBackend(
    name="cookie",
    transport=cookie_transport,
    get_strategy=get_database_strategy,
)

fastapi_users = FastAPIUsers[User, uuid.UUID](get_user_manager, [auth_backend])

current_active_user = fastapi_users.current_user(active=True)
# 401 if not logged in at all, 403 if logged in but is_superuser is False --
# no self-service path sets is_superuser (UserCreate doesn't expose it),
# so this can only ever be true for an account promoted directly in the DB.
current_superuser = fastapi_users.current_user(active=True, superuser=True)
