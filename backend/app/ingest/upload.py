import shutil
import zipfile
from pathlib import Path
from uuid import uuid4

from app.core.config import settings

ALLOWED_EXTENSIONS = {".pdf", ".zip", ".dxf", ".xlsx", ".xls", ".csv", ".txt"}
MAX_ZIP_MEMBERS = 200
MAX_ZIP_UNCOMPRESSED_BYTES = 200 * 1024 * 1024  # 200 MB


def sanitize_filename(filename: str) -> str:
    """Strip directory traversal and unsafe characters from an uploaded filename."""
    base = Path(filename).name
    cleaned = "".join(ch if ch.isalnum() or ch in {".", "-", "_"} else "_" for ch in base)
    return cleaned or f"upload_{uuid4().hex[:8]}"


def save_uploaded_bytes(project_id: str, filename: str, content: bytes) -> list[Path]:
    """Save an uploaded file safely, expanding ZIP archives with path-traversal and size guards."""
    safe_name = sanitize_filename(filename)
    ext = Path(safe_name).suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise ValueError(f"Unsupported file extension: {ext}")

    max_bytes = settings.MAX_UPLOAD_MB * 1024 * 1024
    if len(content) > max_bytes:
        raise ValueError(f"File {safe_name} exceeds {settings.MAX_UPLOAD_MB} MB limit")

    dest_dir = Path(settings.UPLOAD_DIR) / sanitize_filename(project_id)
    dest_dir.mkdir(parents=True, exist_ok=True)
    target = dest_dir / safe_name
    target.write_bytes(content)

    if ext != ".zip":
        return [target]

    extracted: list[Path] = []
    with zipfile.ZipFile(target, "r") as zf:
        members = zf.infolist()
        if len(members) > MAX_ZIP_MEMBERS:
            raise ValueError(f"ZIP archive exceeds maximum {MAX_ZIP_MEMBERS} entries")

        total_size = sum(m.file_size for m in members)
        if total_size > MAX_ZIP_UNCOMPRESSED_BYTES:
            raise ValueError("ZIP archive uncompressed size exceeds safety limit")

        for member in members:
            if member.is_dir():
                continue
            member_name = sanitize_filename(member.filename)
            member_ext = Path(member_name).suffix.lower()
            if member_ext not in ALLOWED_EXTENSIONS or member_ext == ".zip":
                continue
            out_path = (dest_dir / member_name).resolve()
            if not str(out_path).startswith(str(dest_dir.resolve())):
                raise ValueError("Unsafe ZIP member path detected")
            with zf.open(member, "r") as src, out_path.open("wb") as dst:
                shutil.copyfileobj(src, dst)
            extracted.append(out_path)
    return extracted
