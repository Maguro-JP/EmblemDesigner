"""Local HTTP bridge for the standalone EmblemDesigner crest tool."""
import json
import sys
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
    # Bound how long a half-sent request may hold a handler thread.
    timeout = 30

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
            self._send_json_error(404, "Not found")
            return
        try:
            length = int(self.headers.get("Content-Length", "0"))
        except (TypeError, ValueError):
            self._send_json_error(400, "Invalid Content-Length")
            return
        if length <= 0:
            self._send_json_error(400, "Empty emblem request body")
            return
        if length > MAX_BODY:
            self._send_json_error(413, "Invalid emblem request size")
            return
        try:
            data = json.loads(self.rfile.read(length))
            fmt = parse_qs(route.query).get("format", ["svg"])[0].lower()
            if fmt != "svg":
                raise EmblemError("format must be svg")
            payload = build_svg(data).encode()
        except EmblemError as e:
            self._send_json_error(400, str(e))
            return
        except json.JSONDecodeError as e:
            self._send_json_error(400, str(e))
            return
        except Exception as e:  # noqa: BLE001  implementation bug: log + 500, never a silent 400
            print(f"EmblemDesigner: unexpected error: {e!r}", file=sys.stderr)
            self._send_json_error(500, "Internal error")
            return
        self.send_response(200)
        self.send_header("Content-Type", "image/svg+xml")
        self.send_header("Content-Length", str(len(payload)))
        self.send_header("Content-Disposition", 'attachment; filename="emblem.svg"')
        self.end_headers()
        self.wfile.write(payload)


if __name__ == "__main__":
    print("EmblemDesigner: http://127.0.0.1:8768/")
    ThreadingHTTPServer(("127.0.0.1", 8768), Handler).serve_forever()
