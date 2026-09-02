from pathlib import Path

# Sibling to app/, not inside it: this directory is never on Python's
# import path and nothing here is ever executed as code — files that land
# here are inert data, full stop. See README "File attachments" for why
# that separation matters.
UPLOAD_DIR = Path(__file__).resolve().parent.parent / "uploads"
UPLOAD_DIR.mkdir(exist_ok=True)

# Real magic-byte signatures, checked against actual file content — not the
# filename extension and not the client-supplied Content-Type header,
# because both of those are just strings the client typed and can lie
# about. This is what the file actually starts with.
_IMAGE_SIGNATURES: dict[str, tuple[bytes, ...]] = {
    "image/jpeg": (b"\xff\xd8\xff",),
    "image/png": (b"\x89PNG\r\n\x1a\n",),
    "image/gif": (b"GIF87a", b"GIF89a"),
}

EXTENSION_FOR_CONTENT_TYPE = {
    "image/jpeg": ".jpg",
    "image/png": ".png",
    "image/gif": ".gif",
}


def sniff_image_content_type(header: bytes) -> str | None:
    """Returns the real content type based on file signature bytes, or
    None if the content doesn't match any allowed image format."""
    for content_type, signatures in _IMAGE_SIGNATURES.items():
        if any(header.startswith(sig) for sig in signatures):
            return content_type
    return None
