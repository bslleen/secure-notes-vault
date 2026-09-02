from fastapi import APIRouter, Depends

from app.auth import current_active_user
from app.models.user import User
from app.schemas.user import UserRead

router = APIRouter()


@router.get("/users/me", response_model=UserRead)
def read_current_user(user: User = Depends(current_active_user)):
    """Protected test route. current_active_user reads the session cookie,
    looks up the matching access_token row via DatabaseStrategy, and 401s
    automatically if it's missing/expired — no auth check written here."""
    return user
