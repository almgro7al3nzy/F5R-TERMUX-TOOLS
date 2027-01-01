import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse
from app.modules.diagnostics import collect_diagnostics
from app.modules.projects import ProjectManager

def serve(settings, store):
    manager = ProjectManager(settings.workspace or settings.root / "workspace", store)
    static_dir = settings.root / "app" / "web" / "static"

    class Handler(BaseHTTPRequestHandler):
        def send_json(self, payload, status=200):
            body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            path = urlparse(self.path).path
            if path == "/api/status": self.send_json({"ok": True, "language": settings.language, "host": settings.host, "port": settings.port})
            elif path == "/api/projects": self.send_json({"projects": store.list_projects()})
            elif path == "/api/diagnostics": self.send_json(collect_diagnostics(manager.workspace))
            elif path == "/api/events": self.send_json({"events": store.list_events()})
            elif path in ("/", "/index.html"): self.static("index.html")
            elif path in ("/app.js", "/styles.css"): self.static(path[1:])
            else: self.send_json({"error": "Not found"}, 404)

        def static(self, filename):
            if filename not in {"index.html", "app.js", "styles.css"}:
                self.send_json({"error": "Not found"}, 404); return
            file = static_dir / filename
            if not file.is_file(): self.send_json({"error": "UI asset missing"}, 500); return
            body = file.read_bytes()
            kind = "text/html" if filename.endswith(".html") else ("text/javascript" if filename.endswith(".js") else "text/css")
            self.send_response(200)
            self.send_header("Content-Type", kind + "; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("X-Content-Type-Options", "nosniff")
            self.end_headers()
            self.wfile.write(body)

        def do_POST(self):
            if urlparse(self.path).path != "/api/projects": self.send_json({"error":"Not found"},404); return
            try:
                length = int(self.headers.get("Content-Length","0"))
                if length < 2 or length > 4096: raise ValueError("Invalid request size.")
                payload = json.loads(self.rfile.read(length).decode("utf-8"))
                if not isinstance(payload,dict) or not isinstance(payload.get("name"),str): raise ValueError("Project name is required.")
                self.send_json({"ok":True,"project":manager.create(payload["name"])},201)
            except FileExistsError as exc: self.send_json({"error":str(exc)},409)
            except (ValueError, UnicodeDecodeError, json.JSONDecodeError) as exc: self.send_json({"error":str(exc)},400)
            except Exception: self.send_json({"error":"Internal server error"},500)

    httpd = ThreadingHTTPServer((settings.host, settings.port), Handler)
    try: httpd.serve_forever()
    finally: httpd.server_close()
