"""Local HTTP transport for the editor."""

import json
import re
import secrets
import shutil
import threading
import traceback
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from .paths import HOME, DEMO, WEB
from .session import preview
from .project_store import select_project, read_project, write_project
from .typography import PRESETS


def editor_assets():
    files = {
        "": (WEB / "index.html", "text/html; charset=utf-8"),
        "editor.css": (WEB / "editor.css", "text/css; charset=utf-8"),
    }
    for path in WEB.glob("*.mjs"):
        files[path.name] = (path, "text/javascript; charset=utf-8")
    for name in PRESETS:
        files["type-" + name] = (HOME / f"type-{name}.png", "image/png")
    return files


class LocalServer(ThreadingHTTPServer):
    def __init__(self, session):
        super().__init__(("127.0.0.1", 0), Handler)
        self.session = session
        self.lock = threading.Lock()
        self.assets = editor_assets()
        self.host = f"127.0.0.1:{self.server_port}"
        self.origin = "http://" + self.host
        self.prefix = "/" + secrets.token_hex(20) + "/"
        self.url = self.origin + self.prefix


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def send(self, content, typ="application/json", code=200):
        if typ == "application/json":
            content = json.dumps(content, ensure_ascii=False).encode()
        self.send_response(code)
        self.send_header("Content-Type", typ)
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("Content-Length", str(len(content)))
        self.end_headers()
        self.wfile.write(content)

    def valid(self):
        return (
            self.headers.get("Host") == self.server.host
            and self.headers.get("Origin", self.server.origin) == self.server.origin
            and self.path.startswith(self.server.prefix)
        )

    def send_video(self, path, mime):
        if not path or not path.is_file():
            return self.send_error(404)
        size = path.stat().st_size
        header = self.headers.get("Range")
        start, end = 0, size - 1
        if header:
            match = re.fullmatch(r"bytes=(\d*)-(\d*)", header.strip())
            if not match or (not match[1] and not match[2]):
                return self.send_error(416)
            if match[1]:
                start = int(match[1])
                if match[2]:
                    end = min(end, int(match[2]))
            else:
                start = max(0, size - int(match[2]))
            if start > end:
                return self.send_error(416)
        self.send_response(206 if header else 200)
        self.send_header("Content-Type", mime)
        self.send_header("Accept-Ranges", "bytes")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(end - start + 1))
        if header:
            self.send_header("Content-Range", f"bytes {start}-{end}/{size}")
        self.end_headers()
        with path.open("rb") as f:
            f.seek(start)
            left = end - start + 1
            while left:
                chunk = f.read(min(left, 1024 * 1024))
                if not chunk:
                    break
                self.wfile.write(chunk)
                left -= len(chunk)

    def do_GET(self):
        if not self.valid():
            return self.send_error(403)
        route = self.path[len(self.server.prefix) :].split("?", 1)[0]
        session = self.server.session
        if route in ("candidate-video", "source-video"):
            return self.send_video(
                session.candidate if route == "candidate-video" else session.source,
                session.candidate_mime if route == "candidate-video" else session.source_mime,
            )
        if route in self.server.assets:
            path, mime = self.server.assets[route]
            return self.send(path.read_bytes(), mime)
        if route == "style":
            return self.send(session.read_style())
        if route == "project-state":
            return self.send(session.project_preferences())
        if route == "status":
            return self.send({"status": session.status})
        if route in ["result.mp4", "result.mov", "demo.mp4"]:
            path = session.render / route if route.startswith("result.") else DEMO
            if not path.exists():
                return self.send_error(404)
            with path.open("rb") as f:
                self.send_response(200)
                self.send_header("Content-Type", "video/quicktime" if route.endswith(".mov") else "video/mp4")
                if route.startswith("result."):
                    self.send_header("Content-Disposition", f'attachment; filename="TypeReel.{route.rsplit(".", 1)[1]}"')
                self.send_header("Content-Length", str(path.stat().st_size))
                self.send_header("Cache-Control", "no-store")
                self.end_headers()
                shutil.copyfileobj(f, self.wfile)
            return
        return self.send_error(404)

    def do_POST(self):
        if not self.valid():
            return self.send_error(403)
        route = self.path[len(self.server.prefix) :]
        session = self.server.session
        try:
            size = int(self.headers.get("Content-Length", "0"))
            if route == "quit":
                self.send({})
                threading.Thread(target=self.server.shutdown).start()
                return
            if route == "sprite":
                if not 0 < size < 50000:
                    raise ValueError("Invalid cue")
                return self.send(preview(json.loads(self.rfile.read(size))), "image/png")
            with self.server.lock:
                limit = 8 * 1024**2 if route in ("project-state", "project-write") else 1024**2
                if not 0 < size < limit:
                    raise ValueError("Invalid request.")
                data = json.loads(self.rfile.read(size))
                actions = {
                    "save": session.save_style,
                    "project-state": session.save_project_preferences,
                    "project-select": select_project,
                    "project-read": read_project,
                    "project-write": write_project,
                    "select-video": session.select_video,
                    "locate-video": session.locate_video,
                    "commit-video": session.commit_video,
                    "sync": session.sync,
                    "export": session.export,
                }
                if route not in actions:
                    return self.send_error(404)
                self.send(actions[route](data))
        except Exception as error:
            traceback.print_exc()
            self.send({"error": str(error)[:500]}, code=400)
