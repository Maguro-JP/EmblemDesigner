"""Tests for server.py: error format and status codes for the API.

Regression tests for the 2026-12-06 findings B7 (mixed HTML/JSON error
formats, 413 used for an empty body) and D2 (over-broad exception
catching turned implementation bugs into 400s).
"""
import http.client
import json
import threading
import unittest
from http.server import ThreadingHTTPServer
from unittest import mock

import server


def _request(method, path, body=None, headers=None):
    httpd = ThreadingHTTPServer(("127.0.0.1", 0), server.Handler)
    port = httpd.server_address[1]
    t = threading.Thread(target=httpd.serve_forever, daemon=True)
    t.start()
    try:
        conn = http.client.HTTPConnection("127.0.0.1", port, timeout=10)
        conn.request(method, path, body=body, headers=headers or {})
        resp = conn.getresponse()
        data = resp.read()
        conn.close()
        return resp.status, resp.getheader("Content-Type") or "", data
    finally:
        httpd.shutdown()
        httpd.server_close()


class TestApiErrors(unittest.TestCase):
    def test_empty_body_is_400_json_not_413_html(self):
        status, ctype, data = _request(
            "POST", "/api/emblem?format=svg", body=b"",
            headers={"Content-Type": "application/json"})
        self.assertEqual(status, 400)
        self.assertIn("application/json", ctype)
        self.assertIn("error", json.loads(data))

    def test_oversized_body_is_413_json(self):
        status, ctype, data = _request(
            "POST", "/api/emblem?format=svg",
            body=b"x" * (server.MAX_BODY + 1),
            headers={"Content-Type": "application/json"})
        self.assertEqual(status, 413)
        self.assertIn("application/json", ctype)
        self.assertIn("error", json.loads(data))

    def test_unknown_route_post_is_404_json(self):
        status, ctype, data = _request(
            "POST", "/api/other", body=b"{}",
            headers={"Content-Type": "application/json"})
        self.assertEqual(status, 404)
        self.assertIn("application/json", ctype)

    def test_invalid_spec_is_400_json(self):
        status, ctype, data = _request(
            "POST", "/api/emblem?format=svg",
            body=json.dumps({"name": ""}).encode(),
            headers={"Content-Type": "application/json"})
        self.assertEqual(status, 400)
        self.assertIn("error", json.loads(data))

    def test_bad_format_is_400_json(self):
        status, ctype, data = _request(
            "POST", "/api/emblem?format=png",
            body=json.dumps({"name": "Maguro"}).encode(),
            headers={"Content-Type": "application/json"})
        self.assertEqual(status, 400)
        self.assertIn("error", json.loads(data))

    def test_valid_spec_returns_svg(self):
        status, ctype, data = _request(
            "POST", "/api/emblem?format=svg",
            body=json.dumps({"name": "Maguro"}).encode(),
            headers={"Content-Type": "application/json"})
        self.assertEqual(status, 200)
        self.assertIn("image/svg+xml", ctype)
        self.assertTrue(data.startswith(b"<svg "))

    def test_unexpected_error_is_500_not_400(self):
        with mock.patch.object(server, "build_svg",
                               side_effect=RuntimeError("boom")):
            status, ctype, data = _request(
                "POST", "/api/emblem?format=svg",
                body=json.dumps({"name": "Maguro"}).encode(),
                headers={"Content-Type": "application/json"})
        self.assertEqual(status, 500)
        self.assertIn("application/json", ctype)


if __name__ == "__main__":
    unittest.main()
