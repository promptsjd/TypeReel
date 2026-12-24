"""Read and save user-selected project files with external-change detection."""
import hashlib
import json
import os
import tempfile
from pathlib import Path

from .file_dialog import choose_file

LIMIT = 8 * 1024 * 1024
FILTER = "TypeReel project|*.typereel"


def local_path(value):
    path = Path(value)
    if (os.name == "nt" and (not path.is_absolute() or path.drive.startswith("\\\\"))) or path.suffix.lower() != ".typereel":
        raise ValueError("Choose a TypeReel project on a local or mapped drive.")
    return path


def revision(path):
    try:
        with path.open("rb") as source:
            data = source.read(LIMIT + 1)
    except FileNotFoundError:
        return None
    if len(data) >= LIMIT:
        raise ValueError("Project file is too large.")
    return hashlib.sha256(data).hexdigest()


def select_project(data):
    mode = data.get("mode")
    if mode not in ("open", "save"):
        raise ValueError("Invalid project operation.")
    path = choose_file("Open project" if mode == "open" else "Save project", FILTER,
                       save=mode == "save", suggested_name="TypeReel.typereel")
    if not path:
        return {"cancelled": True}
    selected = local_path(path)
    return {"path": str(selected), "revision": revision(selected)}


def read_project(data):
    path = local_path(data["path"])
    try:
        with path.open("rb") as source:
            raw = source.read(LIMIT)
    except OSError as exc:
        raise ValueError("The saved project could not be opened.") from exc
    if len(raw) >= LIMIT:
        raise ValueError("Project file is too large.")
    try:
        project = json.loads(raw.decode("utf-8-sig"))
    except (UnicodeError, ValueError) as exc:
        raise ValueError("This project file cannot be read.") from exc
    return {"project": project, "path": str(path), "revision": hashlib.sha256(raw).hexdigest()}


def write_project(data):
    path = local_path(data["path"])
    if revision(path) != data.get("revision"):
        raise ValueError("The project file changed or moved. Open it again or use Save as to avoid overwriting it.")
    raw = json.dumps(data["project"], ensure_ascii=False, indent=2).encode("utf-8")
    if len(raw) >= LIMIT:
        raise ValueError("Project file is too large.")
    temp_path = None
    try:
        with tempfile.NamedTemporaryFile(dir=path.parent, prefix=".typereel-", suffix=".tmp", delete=False) as out:
            temp_path = Path(out.name)
            out.write(raw)
        if revision(path) != data.get("revision"):
            raise ValueError("The project file changed or moved. Open it again or use Save as to avoid overwriting it.")
        os.replace(temp_path, path)
    finally:
        if temp_path:
            temp_path.unlink(missing_ok=True)
    return {"path": str(path), "revision": hashlib.sha256(raw).hexdigest()}
