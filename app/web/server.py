import json
import logging
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse
from app.modules.diagnostics import collect_diagnostics
from app.modules.projects import ProjectManager
from app.modules.proxy_manager import ProxyManager
from app.ai_council.api import CouncilRoutes
from app.modules.social_analytics import import_csv, compare_snapshots
from app.core.error_logging import recent_errors


def serve(settings, store, proxy_manager=None):
    manager = ProjectManager(settings.workspace or settings.root / "workspace", store)
    static_dir = settings.root / "app" / "web" / "static"
    council = CouncilRoutes(settings)
    proxy = proxy_manager or ProxyManager(settings.root)
    logger = logging.getLogger("f5r.http")

    class Handler(BaseHTTPRequestHandler):
        def send_json(self, payload, status=200):
            body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            path = urlparse(self.path).path
            if council.get(self, path):
                return
            if path == "/api/status":
                self.send_json({"ok": True, "language": settings.language, "host": settings.host, "port": settings.port})
            elif path == "/api/projects":
                self.send_json({"projects": store.list_projects()})
            elif path == "/api/diagnostics":
                self.send_json(collect_diagnostics(manager.workspace))
            elif path == "/api/events":
                self.send_json({"events": store.list_events()})
            elif path == "/api/errors":
                self.send_json(recent_errors(settings.logs_dir))
            elif path == "/api/network/proxy":
                self.send_json(proxy.status())
            elif path in ("/", "/index.html", "/network"):
                self.static_file("index.html", "text/html")
            elif path == "/app.js":
                self.static_file("app.js", "text/javascript")
            elif path == "/styles.css":
                self.static_file("styles.css", "text/css")
            elif path == "/manifest.webmanifest":
                self.static_file("manifest.webmanifest", "application/manifest+json")
            elif path == "/sw.js":
                self.static_file("sw.js", "text/javascript")
            elif path == "/icon.svg":
                self.static_file("icon.svg", "image/svg+xml")
            elif path == "/social":
                self.static_file("social.html", "text/html")
            elif path == "/social.js":
                self.static_file("social.js", "text/javascript")
            else:
                self.send_json({"error": "Not found"}, 404)

        def static_file(self, filename, content_type):
            allowed = {
                "index.html", "app.js", "styles.css", "council.html",
                "council.js", "council.css", "social.html", "social.js",
                "manifest.webmanifest", "sw.js", "icon.svg",
            }
            if filename not in allowed:
                self.send_json({"error": "Not found"}, 404)
                return
            file = static_dir / filename
            if not file.is_file():
                self.send_json({"error": "UI asset missing"}, 500)
                return
            body = file.read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", content_type + "; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)

        def do_POST(self):
            path = urlparse(self.path).path
            try:
                length = int(self.headers.get("Content-Length", "0"))
                if length < 2 or length > 7 * 1024 * 1024:
                    raise ValueError("Invalid request size.")
                payload = json.loads(self.rfile.read(length).decode("utf-8"))
                if council.post(self, path, payload):
                    return
                if path == "/api/network/proxy":
                    self.send_json(proxy.update(payload))
                    return
                if path == "/api/network/proxy/start":
                    result = proxy.start_psiphon()
                    self.send_json({"result": result, "status": proxy.status()})
                    return
                if path == "/api/network/proxy/test":
                    self.send_json(proxy.test_connection())
                    return
                if path == "/api/social/analyze":
                    if not isinstance(payload, dict) or not isinstance(payload.get("csv"), str):
                        raise ValueError("CSV content is required")
                    self.send_json({"results": compare_snapshots(import_csv(payload["csv"]))})
                    return
                if path != "/api/projects":
                    self.send_json({"error": "Not found"}, 404)
                    return
                if not isinstance(payload, dict) or not isinstance(payload.get("name"), str):
                    raise ValueError("Project name is required.")
                self.send_json({"ok": True, "project": manager.create(payload["name"])}, 201)
            except FileExistsError as exc:
                self.send_json({"error": str(exc)}, 409)
            except (ValueError, UnicodeDecodeError, json.JSONDecodeError) as exc:
                logger.warning("Rejected HTTP request: %s", exc)
                self.send_json({"error": str(exc)}, 400)
            except (RuntimeError, PermissionError, FileNotFoundError) as exc:
                logger.warning("Network integration request failed: %s", exc)
                self.send_json({"error": str(exc)}, 400)
            except Exception:
                logger.exception("Unhandled POST request failure")
                self.send_json({"error": "Internal server error"}, 500)

        def log_message(self, fmt, *args):
            logger.info("HTTP request completed")

    class F5RHTTPServer(ThreadingHTTPServer):
        def handle_error(self, request, client_address):
            logger.exception("Unhandled HTTP handler exception")

    httpd = F5RHTTPServer((settings.host, settings.port), Handler)
    try:
        httpd.serve_forever()
    finally:
        httpd.server_close()
