"""Local HTTP bridge for the standalone EmblemDesigner crest tool."""
import json
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from pathlib import Path
from urllib.parse import urlsplit, parse_qs

from emblem_core import EmblemError, build_svg

ROOT = Path(__file__).resolve().parent
MAX_BODY = 256 * 1024

# Only the files the browser UI actually needs are served. Everything
# else in the repository (sources, tests, docs) stays off the wire.
STATIC_PATHS = {"/", "/index.html"}


class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(ROOT), **kwargs)

    def _static_allowed(self) -> bool:
        return urlsplit(self.path).path in STATIC_PATHS

    def do_GET(self):
        if not self._static_allowed():
            self.send_error(404)
            return
        super().do_GET()

    def do_HEAD(self):
        if not self._static_allowed():
            self.send_error(404)
            return
        super().do_HEAD()

    def _send_json_error(self, status: int, message: str):
        payload = json.dumps({"error": message}).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)

    def do_POST(self):
        route = urlsplit(self.path)
        if route.path != "/api/emblem":
            self.send_error(404)
            return
        try:
            length = int(self.headers.get("Content-Length", "0"))
        except (TypeError, ValueError):
            self._send_json_error(400, "Invalid Content-Length")
            return
        if length <= 0 or length > MAX_BODY:
            self.send_error(413, "Invalid emblem request size")
            return
        try:
            data = json.loads(self.rfile.read(length))
            fmt = parse_qs(route.query).get("format", ["svg"])[0].lower()
            if fmt != "svg":
                raise ValueError("format must be svg")
            payload = build_svg(data).encode()
            self.send_response(200)
            self.send_header("Content-Type", "image/svg+xml")
            self.send_header("Content-Length", str(len(payload)))
            self.send_header("Content-Disposition", 'attachment; filename="emblem.svg"')
            self.end_headers()
            self.wfile.write(payload)
        except (EmblemError, ValueError, TypeError, KeyError, AttributeError,
                json.JSONDecodeError) as e:
            self._send_json_error(400, str(e))


if __name__ == "__main__":
    print("EmblemDesigner: http://127.0.0.1:8768/")
    ThreadingHTTPServer(("127.0.0.1", 8768), Handler).serve_forever()
