"""Parity tests: the browser preview in index.html must mirror emblem_core.

The pure JS functions (everything before `function snapshot`) are loaded
into Node and exercised directly. Regression tests for the 2026-12-06
findings B1 (astral regex range), B2 (validateSpec returned no normalised
spec), B5 (UTF-16 length for initials) and B6 (fmt rounding), plus the
task-level B3 (server rejection must not fall back to a browser SVG).

Skipped when Node is not available.
"""
import json
import shutil
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent
NODE = shutil.which("node")

HARNESS = r"""
const fs = require('fs');
const html = fs.readFileSync(process.argv[2], 'utf8');
const script = html.split('<script>')[1].split('</script>')[0];
const cut = script.indexOf('function snapshot');
const pure = script.slice(0, cut);
const out = {};
eval(pure + `
;out.charA = charWidthFactor('A');
out.charFull = charWidthFactor('\u3042');
out.charAstral = charWidthFactor('\u{20BB7}');
out.fmt0125 = fmt(0.125);
const norm = validateSpec({name:'  Maguro  ', motto:' Hi ', background:'TRANSPARENT', primary:'#AABBCC'});
out.norm = norm;
out.svgUpper = buildSvg({name:'Maguro', background:'TRANSPARENT'});
out.svgDefaults = buildSvg({name:'Maguro'});
out.svgAstral = buildSvg({name:'\u{20BB7}', layout:'crest-only'});
out.svgTrimmed = buildSvg({name:'  Maguro  ', layout:'text-only'});
`);
console.log(JSON.stringify(out));
"""


@unittest.skipUnless(NODE, "Node が無い環境ではブラウザー側の試験をしない")
class TestBrowserParity(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        harness = ROOT / "_parity_harness.js"
        harness.write_text(HARNESS, encoding="utf-8")
        try:
            proc = subprocess.run(
                [NODE, str(harness), str(ROOT / "index.html")],
                capture_output=True, text=True, timeout=30)
        finally:
            harness.unlink(missing_ok=True)
        if proc.returncode != 0:
            raise AssertionError(f"node harness failed: {proc.stderr}")
        cls.out = json.loads(proc.stdout)

    def test_latin_char_is_not_fullwidth(self):  # B1
        self.assertEqual(self.out["charA"], 0.85)

    def test_fullwidth_char_is_fullwidth(self):
        self.assertEqual(self.out["charFull"], 1.06)

    def test_astral_char_is_fullwidth(self):  # B1
        self.assertEqual(self.out["charAstral"], 1.06)

    def test_fmt_matches_python_bankers_rounding(self):  # B6
        self.assertEqual(self.out["fmt0125"], "0.12")

    def test_validate_spec_returns_normalised_spec(self):  # B2
        norm = self.out["norm"]
        self.assertIsInstance(norm, dict)
        self.assertEqual(norm["name"], "Maguro")
        self.assertEqual(norm["motto"], "Hi")
        self.assertEqual(norm["background"], "transparent")
        self.assertEqual(norm["primary"], "#aabbcc")
        self.assertEqual(norm["crest"], "shield")
        self.assertEqual(norm["size"], 512)

    def test_uppercase_transparent_produces_no_background_rect(self):  # B2
        self.assertNotIn('<rect width="1000" height="1000"', self.out["svgUpper"])

    def test_missing_fields_use_defaults_not_undefined(self):  # B2
        self.assertNotIn("undefined", self.out["svgDefaults"])
        self.assertIn('fill="#132c45"', self.out["svgDefaults"])

    def test_trimmed_name_is_drawn(self):  # B2
        self.assertIn(">Maguro</text>", self.out["svgTrimmed"])

    def test_astral_initial_uses_single_char_font_size(self):  # B5
        # crest-only: r=340, one code point -> font-size 340*0.62 = 210.8
        self.assertIn('font-size="210.8"', self.out["svgAstral"])


class TestSaveFallbackSource(unittest.TestCase):
    """B3: a server rejection (HTTP error) must not be reported as a
    connection failure and must not silently save a browser-made SVG."""

    def test_svg_save_does_not_fall_back_on_http_error(self):
        html = (ROOT / "index.html").read_text(encoding="utf-8")
        start = html.index("$('svg').onclick")
        end = html.index("$('png').onclick")
        handler = html[start:end]
        # The !r.ok branch must report the server error and return
        # without downloading anything; a fallback download is only
        # allowed in the fetch network-failure (catch) branch.
        ok_branch = handler.index("if(!r.ok)")
        end = handler.index("return;}", ok_branch) + len("return;}")
        ok_block = handler[ok_branch:end]
        self.assertIn("return", ok_block)
        self.assertNotIn("download(", ok_block)


if __name__ == "__main__":
    unittest.main()
