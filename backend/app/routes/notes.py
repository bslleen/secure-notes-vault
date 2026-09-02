import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth import current_active_user
from app.database import get_db
from app.models.note import Note
from app.models.user import User
from app.rate_limit import note_creation_limiter
from app.schemas.note import NoteCreate, NoteRead, NoteUpdate

router = APIRouter(prefix="/notes", tags=["notes"])


async def get_owned_note(note_id: uuid.UUID, db: AsyncSession, user: User) -> Note:
    note = await db.get(Note, note_id)
    # 404 (not 403) whether the note doesn't exist or just isn't yours —
    # a 403 would confirm to an attacker that a given note_id belongs to
    # someone else, leaking which ids are in use.
    if note is None or note.owner_id != user.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Note not found")
    return note


@router.post("", response_model=NoteRead, status_code=status.HTTP_201_CREATED)
async def create_note(
    payload: NoteCreate,
    user: User = Depends(current_active_user),
    db: AsyncSession = Depends(get_db),
) -> Note:
    # 50/hour per user: generous for real use, but an unlimited note-create
    # endpoint is a standing invitation for spam/scripted abuse.
    note_creation_limiter.check(f"user:{user.id}")
    note = Note(owner_id=user.id, title=payload.title, body=payload.body)
    db.add(note)
    await db.commit()
    await db.refresh(note)
    return note


@router.get("", response_model=list[NoteRead])
async def list_notes(
    user: User = Depends(current_active_user),
    db: AsyncSession = Depends(get_db),
) -> list[Note]:
    result = await db.execute(
        select(Note).where(Note.owner_id == user.id).order_by(Note.updated_at.desc())
    )
    return list(result.scalars().all())


@router.get("/search", response_model=list[NoteRead])
async def search_notes(
    q: str,
    user: User = Depends(current_active_user),
    db: AsyncSession = Depends(get_db),
) -> list[Note]:
    # `q` is bound as a parameter value by the ORM, never spliced into SQL
    # text — see the injection-prevention writeup for what that changes.
    result = await db.execute(
        select(Note)
        .where(Note.owner_id == user.id, Note.title.ilike(f"%{q}%"))
        .order_by(Note.updated_at.desc())
    )
    return list(result.scalars().all())


@router.get("/{note_id}", response_model=NoteRead)
async def get_note(
    note_id: uuid.UUID,
    user: User = Depends(current_active_user),
    db: AsyncSession = Depends(get_db),
) -> Note:
    return await get_owned_note(note_id, db, user)


@router.put("/{note_id}", response_model=NoteRead)
async def update_note(
    note_id: uuid.UUID,
    payload: NoteUpdate,
    user: User = Depends(current_active_user),
    db: AsyncSession = Depends(get_db),
) -> Note:
    note = await get_owned_note(note_id, db, user)
    if payload.title is not None:
        note.title = payload.title
    if payload.body is not None:
        note.body = payload.body
    await db.commit()
    await db.refresh(note)
    return note


@router.delete("/{note_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_note(
    note_id: uuid.UUID,
    user: User = Depends(current_active_user),
    db: AsyncSession = Depends(get_db),
) -> None:
    note = await get_owned_note(note_id, db, user)
    await db.delete(note)
    await db.commit()
