from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth import current_superuser
from app.database import get_db
from app.models.note import Note
from app.models.user import User

router = APIRouter(prefix="/admin", tags=["admin"])


@router.get("/stats")
async def get_stats(
    # The real access control is this dependency, not the router's tag or
    # any frontend nav item -- it runs on every request to this path,
    # regardless of how the request was made.
    _: User = Depends(current_superuser),
    db: AsyncSession = Depends(get_db),
) -> dict[str, int]:
    total_users = (await db.execute(select(func.count()).select_from(User))).scalar_one()
    total_notes = (await db.execute(select(func.count()).select_from(Note))).scalar_one()
    return {"total_users": total_users, "total_notes": total_notes}
