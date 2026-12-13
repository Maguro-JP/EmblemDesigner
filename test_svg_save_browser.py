"""Run the real EmblemDesigner save buttons in Chrome."""
import os
from pathlib import Path
import threading
import unittest
from xml.etree import ElementTree

import server

try:
    from playwright.sync_api import sync_playwright
except ImportError:
    sync_playwright = None

SVG = b'<svg xmlns="http://www.w3.org/2000/svg"><path d="M1 2L3 4"/></svg>'


@unittest.skipIf(sync_playwright is None, "Playwright not installed")
class SvgSaveBrowser(unittest.TestCase):
    def test_save_button(self):
        httpd = server.ThreadingHTTPServer(("127.0.0.1", 0), server.Handler)
        worker = threading.Thread(target=httpd.serve_forever, daemon=True)
        worker.start()
        self.addCleanup(httpd.server_close)
        self.addCleanup(worker.join)
        self.addCleanup(httpd.shutdown)
        root = f"http://127.0.0.1:{httpd.server_port}"
        reject = "保存しませんでした"
        cases = {
            "live": (None, None, None, "SVGを保存しました"),
            "valid": (200, "image/svg+xml; charset=utf-8", SVG, "SVGを保存しました"),
            "html": (200, "text/html", b"<html><title>Maintenance</title></html>", reject),
            "mislabeled_xml": (200, "image/svg+xml", b"<html/>", reject),
            "truncated": (200, "image/svg+xml", SVG[:-6], reject),
            "no-type": (200, None, SVG, reject),
            "body-read-fails": (200, "image/svg+xml", SVG, reject),
            "http400": (400, "application/json", b'{"error":"fixture validation"}', "fixture validation"),
            "offline": (0, None, None, "ブラウザーで生成したSVGを保存しました"),
            "png": (None, None, None, "PNGを出力しました"),
        }
        with sync_playwright() as p:
            browser = p.chromium.launch(executable_path=os.environ.get("CHROME_EXECUTABLE"))
            for name, (code, mime, body, status) in cases.items():
                with self.subTest(scenario=name):
                    page = browser.new_page(accept_downloads=True)
                    try:
                        if name == "body-read-fails":
                            # The fetch itself succeeds; reading the received body fails.
                            page.add_init_script("""
                                const real = window.fetch;
                                window.fetch = async function(...args) {
                                    const response = await real.apply(this,args);
                                    if (String(args[0]).startsWith('/api/emblem?')) {
                                        response.blob = async () => { throw new TypeError('body unavailable'); };
                                    }
                                    return response;
                                };
                            """)
                        page.goto(root)
                        if code is not None:
                            def intercept(route):
                                if code == 0:
                                    route.abort()
                                else:
                                    kw = {"content_type": mime} if mime is not None else {}
                                    route.fulfill(status=code, body=body, **kw)
                            page.route("**/api/emblem?format=svg", intercept)
                        events = []
                        page.on("download", lambda d: events.append(d.suggested_filename))
                        is_png = name == "png"
                        button = page.locator("#png" if is_png else "#svg")
                        before = page.locator("#status").inner_text()
                        if name in ("live", "valid", "offline", "png"):
                            with page.expect_download(timeout=4000) as result:
                                button.click()
                            dl = result.value
                            self.assertEqual(dl.suggested_filename, "emblem.png" if is_png else "emblem.svg")
                            raw = Path(dl.path()).read_bytes()
                            if is_png:
                                self.assertTrue(raw.startswith(b"\x89PNG\r\n\x1a\n"))
                            else:
                                self.assertEqual(ElementTree.fromstring(raw).tag, "{http://www.w3.org/2000/svg}svg")
                            if name == "valid":
                                self.assertEqual(raw, SVG)
                        else:
                            button.click()
                        page.wait_for_function("(before) => document.querySelector('#status').textContent !== before",
                                               arg=before, timeout=4000)
                        self.assertIn(status, page.locator("#status").inner_text())
                        if name not in ("live", "valid", "offline", "png"):
                            self.assertEqual(events, [])
                    finally:
                        page.close()
            browser.close()


if __name__ == "__main__":
    unittest.main()
