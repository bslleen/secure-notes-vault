import uuid

from fastapi import APIRouter, Depends, HTTPException, UploadFile, status
from fastapi.responses import FileResponse
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth import current_active_user
from app.database import get_db
from app.models.attachment import Attachment
from app.models.user import User
from app.routes.notes import get_owned_note
from app.schemas.attachment import AttachmentRead
from app.storage import EXTENSION_FOR_CONTENT_TYPE, UPLOAD_DIR, sniff_image_content_type

router = APIRouter(prefix="/notes/{note_id}/attachments", tags=["attachments"])

# 5 MB is generous for a note attachment and cheap insurance against
# someone using the upload endpoint to fill the disk.
MAX_UPLOAD_BYTES = 5 * 1024 * 1024


@router.post("", response_model=AttachmentRead, status_code=status.HTTP_201_CREATED)
async def upload_attachment(
    note_id: uuid.UUID,
    file: UploadFile,
    user: User = Depends(current_active_user),
    db: AsyncSession = Depends(get_db),
) -> Attachment:
    note = await get_owned_note(note_id, db, user)

    contents = await file.read(MAX_UPLOAD_BYTES + 1)
    if len(contents) > MAX_UPLOAD_BYTES:
        raise HTTPException(status.HTTP_413_REQUEST_ENTITY_TOO_LARGE, "File too large")

    # The filename and the client's Content-Type header are both just
    # strings the caller chose — neither is trustworthy. What the file
    # actually starts with is not something a request can lie about.
    detected_type = sniff_image_content_type(contents[:16])
    if detected_type is None:
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST,
            "File content is not a recognized image format",
        )

    stored_name = f"{uuid.uuid4().hex}{EXTENSION_FOR_CONTENT_TYPE[detected_type]}"
    (UPLOAD_DIR / stored_name).write_bytes(contents)

    attachment = Attachment(
        note_id=note.id,
        original_filename=file.filename or stored_name,
        content_type=detected_type,
        stored_filename=stored_name,
        size_bytes=len(contents),
    )
    db.add(attachment)
    await db.commit()
    await db.refresh(attachment)
    return attachment


@router.get("", response_model=list[AttachmentRead])
async def list_attachments(
    note_id: uuid.UUID,
    user: User = Depends(current_active_user),
    db: AsyncSession = Depends(get_db),
) -> list[Attachment]:
    note = await get_owned_note(note_id, db, user)
    result = await db.execute(select(Attachment).where(Attachment.note_id == note.id))
    return list(result.scalars().all())


@router.get("/{attachment_id}")
async def download_attachment(
    note_id: uuid.UUID,
    attachment_id: uuid.UUID,
    user: User = Depends(current_active_user),
    db: AsyncSession = Depends(get_db),
) -> FileResponse:
    note = await get_owned_note(note_id, db, user)
    attachment = await db.get(Attachment, attachment_id)
    if attachment is None or attachment.note_id != note.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Attachment not found")
    return FileResponse(
        UPLOAD_DIR / attachment.stored_filename,
        media_type=attachment.content_type,
        filename=attachment.original_filename,
    )
