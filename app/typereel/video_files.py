"""Select and stage local videos without exposing browser file permissions."""
import os
import mimetypes
import hashlib
from pathlib import Path

from .file_dialog import choose_file

MAX_SIZE = 4 * 1024**3


def choose_video():
    return choose_file("Choose video", "Video files|*.mp4;*.mov;*.m4v;*.webm;*.mkv;*.avi|All files|*.*")


def stage_video(path, target, expected=None):
    source = Path(path)
    if os.name == "nt" and (not source.is_absolute() or source.drive.startswith("\\\\")):
        raise ValueError("Choose a video on a local or mapped drive.")
    try:
        stat = source.stat()
        if not source.is_file() or not 0 < stat.st_size <= MAX_SIZE:
            raise ValueError("Choose a video below 4 GB.")
        if expected and ((expected.get("name") and source.name != expected["name"]) or
                         stat.st_size != expected.get("size")):
            raise ValueError("This video does not match the saved project.")
        digest = hashlib.sha256()
        with source.open("rb") as inp, target.open("wb") as out:
            while chunk := inp.read(1024 * 1024):
                digest.update(chunk)
                out.write(chunk)
        fingerprint = digest.hexdigest()
        after = source.stat()
        if after.st_size != stat.st_size or after.st_mtime_ns != stat.st_mtime_ns:
            target.unlink(missing_ok=True)
            raise ValueError("The video changed while opening. Try again.")
        if expected and expected.get("sha256") and fingerprint != expected["sha256"]:
            target.unlink(missing_ok=True)
            raise ValueError("This video does not match the saved project.")
        return {"name": source.name, "size": stat.st_size, "path": str(source.resolve()),
                "sha256": fingerprint,
                "mime": mimetypes.guess_type(source.name)[0] or "application/octet-stream"}
    except OSError as exc:
        target.unlink(missing_ok=True)
        raise ValueError("The video is missing or cannot be read.") from exc
