"""Serve this project's interface and its single local engine on loopback."""
from argparse import ArgumentParser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import json
import threading
import webbrowser

from src.workspace import prepare, execute, ROOT, NAME

STATIC = {
    "/web/space.woff": ("web/space.woff", "font/woff"),
    "/": ("index.html", "text/html; charset=utf-8"),
    "/index.html": ("index.html", "text/html; charset=utf-8"),
    "/web/app.js": ("web/app.js", "text/javascript; charset=utf-8"),
    "/web/project.js": ("web/project.js", "text/javascript; charset=utf-8"),
    "/web/styles.css": ("web/styles.css", "text/css; charset=utf-8"),
    "/web/mark.svg": ("web/mark.svg", "image/svg+xml"),
}
LIMIT = 24 * 1024 * 1024
slots = threading.BoundedSemaphore(2)


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        # Keep input and request URLs out of the console.
        pass

    def allowed(self):
        host = "127.0.0.1:" + str(self.server.server_port)
        return (self.headers.get("Host") == host and
                self.headers.get("Origin") in (None, "http://" + host))

    def reply(self, status, body, mime="application/json; charset=utf-8"):
        if not isinstance(body, bytes):
            body = json.dumps(body).encode()
        self.send_response(status)
        self.send_header("Content-Type", mime)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Content-Security-Policy",
                         "default-src 'self'; object-src 'none'; base-uri 'none'; "
                         "img-src 'self' blob: data:; media-src blob: data:; "
                         "style-src 'self' 'unsafe-inline'; frame-ancestors 'none'; form-action 'none'")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if not self.allowed():
            return self.reply(403, {"error": "Use the printed loopback address."})
        if self.path not in STATIC:
            return self.reply(404, {"error": "Unknown resource."})
        name, mime = STATIC[self.path]
        self.reply(200, (ROOT / name).read_bytes(), mime)

    def do_POST(self):
        if not self.allowed() or self.path != "/api/run":
            return self.reply(403, {"error": "Use the local workspace."})
        if self.headers.get_content_type() != "application/json":
            return self.reply(415, {"error": "Send JSON."})
        try:
            length = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            length = 0
        if not 0 < length <= LIMIT:
            return self.reply(413, {"error": "Choose a smaller input."})
        if not slots.acquire(blocking=False):
            return self.reply(429, {"error": "Another run is in progress. Try again shortly."})
        try:
            self.connection.settimeout(30)
            payload = json.loads(self.rfile.read(length))
            if not isinstance(payload, dict):
                raise ValueError("Expected a JSON object.")
            response = execute(payload)
        except (ValueError, TypeError, KeyError, RecursionError) as error:
            return self.reply(400, {"error": str(error)[:300] or "Invalid input."})
        except OSError:
            return self.reply(500, {"error": "Could not run locally. Check the project setup."})
        finally:
            slots.release()
        self.reply(200, response)


def serve(port=0):
    prepare()
    return ThreadingHTTPServer(("127.0.0.1", port), Handler)


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=0, help="Use a fixed local port")
    parser.add_argument("--no-browser", action="store_true")
    args = parser.parse_args()
    with serve(args.port) as server:
        url = f"http://127.0.0.1:{server.server_port}/"
        print(f"{NAME}  •  {url}\nPress Ctrl+C to stop.", flush=True)
        if not args.no_browser:
            webbrowser.open(url)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
