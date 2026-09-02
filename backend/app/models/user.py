from fastapi_users_db_sqlalchemy import SQLAlchemyBaseUserTableUUID

from app.models import Base


class User(SQLAlchemyBaseUserTableUUID, Base):
    """Columns (id, email, hashed_password, is_active, is_verified,
    is_superuser) come from SQLAlchemyBaseUserTableUUID — fastapi-users
    owns this shape so its manager/routes can rely on it existing."""

    __tablename__ = "user"
