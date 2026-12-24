"""Local HTTP transport for the editor."""

import json
import secrets
import shutil
import threading
import traceback
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from .paths import HOME, DEMO, WEB
from .session import preview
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

    def do_GET(self):
        if not self.valid():
            return self.send_error(403)
        route = self.path[len(self.server.prefix) :]
        session = self.server.session
        if route in self.server.assets:
            path, mime = self.server.assets[route]
            return self.send(path.read_bytes(), mime)
        if route == "style":
            return self.send(session.read_style())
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
                if route == "video":
                    return self.send(session.upload(self.rfile, size))
                if not 0 < size < 1024**2:
                    raise ValueError("Invalid request.")
                data = json.loads(self.rfile.read(size))
                actions = {
                    "save": session.save_style,
                    "sync": session.sync,
                    "export": session.export,
                }
                if route not in actions:
                    return self.send_error(404)
                self.send(actions[route](data))
        except Exception as error:
            traceback.print_exc()
            self.send({"error": str(error)[:500]}, code=400)
