from fastapi import APIRouter

from app.auth import auth_backend, fastapi_users
from app.schemas.user import UserCreate, UserRead

router = APIRouter()

# POST /auth/register — hashes + stores the user (see app/auth.py UserManager
# via BaseUserManager.create for exactly where hashing happens).
router.include_router(fastapi_users.get_register_router(UserRead, UserCreate))

# POST /auth/cookie/login, POST /auth/cookie/logout — both entirely
# library-provided: login runs UserManager.authenticate() then
# DatabaseStrategy.write_token(); logout runs DatabaseStrategy.destroy_token(),
# which deletes the matching access_token row.
router.include_router(fastapi_users.get_auth_router(auth_backend), prefix="/cookie")
