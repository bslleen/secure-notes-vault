import uuid

from fastapi_users import schemas


class UserRead(schemas.BaseUser[uuid.UUID]):
    """What a client gets back. Note: no password/hash field exists on this
    schema at all — it's not filtered out, it was never given a place to
    go, so a coding mistake elsewhere can't accidentally leak it here."""


class UserCreate(schemas.BaseUserCreate):
    pass


class UserUpdate(schemas.BaseUserUpdate):
    pass
