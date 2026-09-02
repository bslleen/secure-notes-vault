from fastapi_users_db_sqlalchemy.access_token import SQLAlchemyBaseAccessTokenTableUUID

from app.models import Base


class AccessToken(SQLAlchemyBaseAccessTokenTableUUID, Base):
    """One row per active session: (token, user_id, created_at). Login
    inserts a row here; logout deletes it — that row's existence *is* the
    session, so deleting it is a real, immediate invalidation."""

    __tablename__ = "access_token"
