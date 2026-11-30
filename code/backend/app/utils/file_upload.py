from pathlib import Path
from uuid import uuid4

from fastapi import HTTPException, UploadFile, status

from app.config import settings

UPLOAD_ROOT = settings.UPLOAD_DIR / "images"
ALLOWED_CONTENT_TYPES = {"image/jpeg", "image/png", "image/webp", "image/gif"}
MAX_FILE_SIZE_BYTES = 5 * 1024 * 1024


def save_upload_file(file: UploadFile) -> str:
    if file.filename is None or file.filename == "":
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="invalid file")

    if file.content_type not in ALLOWED_CONTENT_TYPES:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="invalid file type")

    file_bytes = file.file.read(MAX_FILE_SIZE_BYTES + 1)
    if len(file_bytes) > MAX_FILE_SIZE_BYTES:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="file too large")

    UPLOAD_ROOT.mkdir(parents=True, exist_ok=True)

    suffix = Path(file.filename).suffix.lower()
    allowed_suffixes = {
        "image/jpeg": {".jpg", ".jpeg"},
        "image/png": {".png"},
        "image/webp": {".webp"},
        "image/gif": {".gif"},
    }
    if suffix not in allowed_suffixes[file.content_type]:
        # StaticFiles infers its response type from the extension. Do not serve
        # an accepted image upload as HTML or another active document type.
        suffix = {"image/jpeg": ".jpg", "image/png": ".png", "image/webp": ".webp", "image/gif": ".gif"}[file.content_type]
    saved_name = f"{uuid4().hex}{suffix}"
    final_path = UPLOAD_ROOT / saved_name
    final_path.write_bytes(file_bytes)

    return f"/uploads/images/{saved_name}"
