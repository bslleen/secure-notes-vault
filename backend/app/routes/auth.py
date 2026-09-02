from fastapi import APIRouter, Depends

from app.auth import auth_backend, fastapi_users
from app.rate_limit import rate_limit_login
from app.schemas.user import UserCreate, UserRead

router = APIRouter()

# POST /auth/register — hashes + stores the user (see app/auth.py UserManager
# via BaseUserManager.create for exactly where hashing happens).
router.include_router(fastapi_users.get_register_router(UserRead, UserCreate))

# POST /auth/cookie/login, POST /auth/cookie/logout — both entirely
# library-provided: login runs UserManager.authenticate() then
# DatabaseStrategy.write_token(); logout runs DatabaseStrategy.destroy_token(),
# which deletes the matching access_token row.
# rate_limit_login caps login attempts at 5 per IP per 15 minutes to close
# the brute-force path; it no-ops on logout (see app/rate_limit.py).
router.include_router(
    fastapi_users.get_auth_router(auth_backend),
    prefix="/cookie",
    dependencies=[Depends(rate_limit_login)],
)
