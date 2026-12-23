"""Chromium text-size regression. Run with Playwright Chromium and Pillow installed.

Optional: set CHROMIUM_EXECUTABLE to an existing Chromium binary.
"""
import io
import os
from pathlib import Path
import unittest

from emblem_core import build_svg

try:
    from PIL import Image
    from playwright.sync_api import sync_playwright
except ImportError:
    sync_playwright = None


@unittest.skipUnless(sync_playwright, "Playwright と Pillow が必要")
class TextFitBrowserTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.driver = sync_playwright().start()
        cls.addClassCleanup(cls.driver.stop)
        cls.browser = cls.driver.chromium.launch(
            executable_path=os.environ.get("CHROMIUM_EXECUTABLE")
        )
        cls.addClassCleanup(cls.browser.close)

    def setUp(self):
        self.page = self.browser.new_page(accept_downloads=True)
        self.addCleanup(self.page.close)
        self.page.goto(Path(__file__).with_name("index.html").as_uri())

    def set_design(self, layout, name, motto):
        spec = dict(layout=layout, name=name, motto=motto, text_color="#ff00ff")
        for key, value in spec.items():
            control = self.page.locator("#" + key)
            if key == "layout":
                control.select_option(value)
            else:
                control.fill(value)
        return spec

    def bounds(self, spec):
        return self.page.evaluate("""svg => {
            const holder = document.createElement('div');
            document.body.append(holder);
            holder.innerHTML = svg;
            const measure = root => [...root.querySelectorAll('text')].slice(-2).map(t => {
                const b = t.getBBox();
                return [b.x, b.x + b.width, t.getAttribute('font-size')];
            });
            const result = [measure(document.querySelector('#preview')), measure(holder)];
            holder.remove();
            return result;
        }""", build_svg(spec))

    def test_text_boxes(self):
        ranges = {
            "crest-left": ((574, 965), (574, 965)),
            "crest-top": ((38, 962), (190, 810)),
            "text-only": ((38, 962), (38, 962)),
        }
        for layout, limits in ranges.items():
            for glyph in ("W", "m", "@", "〒", "星", "🐟"):
                n = 15 if glyph == "🐟" else 30
                with self.subTest(layout=layout, glyph=glyph):
                    spec = self.set_design(layout, glyph * n, glyph * n * 2)
                    ui, server = self.bounds(spec)
                    self.assertEqual([row[2] for row in ui], [row[2] for row in server])
                    for rows in (ui, server):
                        self.assertEqual(len(rows), 2)
                        for (left, right, _), (minimum, maximum) in zip(rows, limits):
                            self.assertGreaterEqual(left, minimum)
                            self.assertLessEqual(right, maximum)

    def test_short_text_unchanged(self):
        for layout, sizes in (("crest-left", ["84", "42"]),
                              ("crest-top", ["88", "40"]),
                              ("text-only", ["96", "44"])):
            with self.subTest(layout=layout):
                spec = self.set_design(layout, "Hi", "Go")
                ui, server = self.bounds(spec)
                self.assertEqual([row[2] for row in ui], sizes)
                self.assertEqual([row[2] for row in server], sizes)

    def test_png_wordmark_not_cut_at_right_edge(self):
        self.set_design("crest-left", "W" * 30, "")
        with self.page.expect_download() as event:
            self.page.locator("#png").click()
        png = event.value
        self.assertEqual(png.suggested_filename, "emblem.png")
        image = Image.open(io.BytesIO(Path(png.path()).read_bytes())).convert("RGB")
        self.assertEqual(image.size, (512, 512))
        pixels = image.get_flattened_data() if hasattr(image, "get_flattened_data") else image.getdata()
        magenta = [i % 512 for i, (r, g, b) in enumerate(pixels)
                   if r > 235 and g < 40 and b > 235]
        self.assertGreater(len(magenta), 50)
        self.assertLess(max(magenta), 492)


if __name__ == "__main__":
    unittest.main()
