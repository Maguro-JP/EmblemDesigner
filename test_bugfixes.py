"""Regression tests for the 2026-12-02 bug report fixes (A/B/C/D/E)."""
import ast
import http.client
import json
import re
import shutil
import socket
import subprocess
import threading
import unittest
from http.server import ThreadingHTTPServer
from pathlib import Path

import server as server_mod
from emblem_core import build_svg, initials

ROOT = Path(__file__).resolve().parent
BASE = {
    "name": "Maguro", "motto": "Fresh Ideas", "crest": "shield", "style": "vintage",
    "primary": "#132c45", "accent": "#c9a227", "text_color": "#17212b",
    "background": "#ffffff", "layout": "crest-top", "size": 512,
}


def _raw_request(raw: bytes):
    with socket.create_connection(("127.0.0.1", _PORT), timeout=5) as s:
        s.sendall(raw)
        chunks = []
        while True:
            try:
                data = s.recv(65536)
            except socket.timeout:
                break
            if not data:
                break
            chunks.append(data)
            if b"\r\n\r\n" in b"".join(chunks) and b"Content-Length" in b"".join(chunks):
                # crude: keep reading until close / timeout handled by server close
                pass
    return b"".join(chunks)


class ServerFixture(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        global _PORT
        cls.httpd = ThreadingHTTPServer(("127.0.0.1", 0), server_mod.Handler)
        _PORT = cls.httpd.server_address[1]
        cls.thread = threading.Thread(target=cls.httpd.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.httpd.shutdown()
        cls.httpd.server_close()

    def conn(self):
        return http.client.HTTPConnection("127.0.0.1", _PORT, timeout=5)


_PORT = None


class TestServerBadInput(ServerFixture):
    def test_invalid_content_length_returns_400(self):
        c = self.conn()
        try:
            c.putrequest("POST", "/api/emblem?format=svg")
            c.putheader("Content-Type", "application/json")
            c.putheader("Content-Length", "abc")
            c.endheaders(b"{}")
            resp = c.getresponse()
            resp.read()
            self.assertEqual(resp.status, 400)
        finally:
            c.close()

    def test_non_object_json_returns_400(self):
        for body in (b"[1,2,3]", b'"hello"', b"123", b"null"):
            with self.subTest(body=body):
                c = self.conn()
                try:
                    c.request("POST", "/api/emblem?format=svg", body=body,
                              headers={"Content-Type": "application/json"})
                    resp = c.getresponse()
                    resp.read()
                    self.assertEqual(resp.status, 400)
                finally:
                    c.close()

    def test_valid_post_still_200(self):
        c = self.conn()
        try:
            c.request("POST", "/api/emblem?format=svg", body=json.dumps(BASE).encode(),
                      headers={"Content-Type": "application/json"})
            resp = c.getresponse()
            body = resp.read()
            self.assertEqual(resp.status, 200)
            self.assertIn(b"<svg", body)
        finally:
            c.close()


class TestStaticAllowlist(ServerFixture):
    def _get(self, path):
        c = self.conn()
        try:
            c.request("GET", path)
            resp = c.getresponse()
            resp.read()
            return resp.status
        finally:
            c.close()

    def test_index_served(self):
        self.assertEqual(self._get("/"), 200)
        self.assertEqual(self._get("/index.html"), 200)

    def test_repo_files_not_served(self):
        for path in ("/server.py", "/emblem_core.py", "/test_emblem_core.py",
                     "/test_bugfixes.py", "/README.md", "/AGENTS.md"):
            with self.subTest(path=path):
                self.assertEqual(self._get(path), 404)


class TestSizeHtml(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.html = (ROOT / "index.html").read_text(encoding="utf-8")

    def test_size_is_number_input_covering_valid_range(self):
        self.assertNotIn('<select id="size">', self.html)
        m = re.search(r'<input[^>]*id="size"[^>]*>', self.html)
        self.assertIsNotNone(m, "size input not found")
        tag = m.group(0)
        self.assertIn('type="number"', tag)
        self.assertIn('min="128"', tag)
        self.assertIn('max="2048"', tag)


class TestInitialsAccents(unittest.TestCase):
    def test_accented_latin_kept_as_base_letter(self):
        self.assertEqual(initials("Émile Zola"), "EZ")
        self.assertEqual(initials("Émile"), "E")
        self.assertEqual(initials("Ümit Yılmaz"), "UY")

    def test_existing_behaviour_kept(self):
        self.assertEqual(initials("Maguro JP"), "MJ")
        self.assertEqual(initials("将史"), "将")


def _run_js_initials(cases):
    html = (ROOT / "index.html").read_text(encoding="utf-8")
    m = re.search(r"function initials\(name\)\{.*?\n?\}", html, re.S)
    # initials body spans multiple lines ending with the fallback return line
    start = html.index("function initials(name)")
    end = html.index("function starPoints")
    snippet = html[start:end]
    script = snippet + "\nconst cases=" + json.dumps(cases) + ";\nconsole.log(JSON.stringify(cases.map(c=>initials(c))));\n"
    out = subprocess.run(["node", "-e", script], capture_output=True, text=True, timeout=20)
    if out.returncode != 0:
        raise AssertionError(f"node failed: {out.stderr}")
    return json.loads(out.stdout.strip().splitlines()[-1])


@unittest.skipUnless(shutil.which("node"), "node が無い環境では JS 試験をしない")
class TestJsInitials(unittest.TestCase):
    def test_accented(self):
        self.assertEqual(_run_js_initials(["Émile Zola", "Émile"]), ["EZ", "E"])

    def test_emoji_only_name_no_lone_surrogate(self):
        result = _run_js_initials(["😀 Smile", "😀"])
        # emoji-only single word falls back to the whole emoji, not "\ud83d"
        self.assertEqual(result[1], "😀")
        self.assertNotIn("\ud83d", result[1])
        # emoji first word is not latin; second word S is the latin initial
        self.assertEqual(result[0], "S")


def _run_js_build_svg(spec):
    html = (ROOT / "index.html").read_text(encoding="utf-8")
    start = html.index("function esc")
    end = html.index("function snapshot")
    snippet = html[start:end]
    script = (snippet + "\nconst spec=" + json.dumps(spec) + ";\n"
              "console.log(buildSvg(spec));\n")
    out = subprocess.run(["node", "-e", script], capture_output=True, text=True, timeout=20)
    if out.returncode != 0:
        raise AssertionError(f"node failed: {out.stderr}")
    return out.stdout


@unittest.skipUnless(shutil.which("node"), "node が無い環境では JS 試験をしない")
class TestJsVintageDoubleFrame(unittest.TestCase):
    JS_BASE = {**BASE, "layout": "crest-only", "motto": ""}

    def test_js_laurel_leaves_not_duplicated(self):
        svg = _run_js_build_svg({**self.JS_BASE, "crest": "laurel"})
        self.assertEqual(svg.count("<ellipse"), 12)

    def test_js_circle_badge_and_crest_not_duplicated(self):
        self.assertEqual(_run_js_build_svg({**self.JS_BASE, "crest": "circle-badge"}).count("<circle"), 3)
        self.assertEqual(_run_js_build_svg({**self.JS_BASE, "crest": "crest"}).count("<polygon"), 1)


class TestVintageDoubleFrame(unittest.TestCase):
    # crest-only layout: no motto ribbon polygons polluting the counts
    ONLY = {**BASE, "layout": "crest-only", "motto": ""}

    def test_laurel_leaves_not_duplicated(self):
        svg = build_svg({**self.ONLY, "crest": "laurel"})
        self.assertEqual(svg.count("<ellipse"), 12)

    def test_circle_badge_inner_ring_not_duplicated(self):
        svg = build_svg({**self.ONLY, "crest": "circle-badge"})
        # main outer + main inner ring + one double-frame outer = 3
        self.assertEqual(svg.count("<circle"), 3)

    def test_crest_star_not_duplicated(self):
        svg = build_svg({**self.ONLY, "crest": "crest"})
        self.assertEqual(svg.count("<polygon"), 1)
        # double frame is shield paths only: 2 paths total
        self.assertEqual(svg.count("<path"), 2)

    def test_shield_and_star_double_frame_kept(self):
        self.assertEqual(build_svg({**self.ONLY, "crest": "shield"}).count("<path"), 2)
        self.assertEqual(build_svg({**self.ONLY, "crest": "star"}).count("<polygon"), 2)

    def test_non_vintage_counts_unchanged(self):
        svg = build_svg({**self.ONLY, "style": "classic", "crest": "laurel"})
        self.assertEqual(svg.count("<ellipse"), 12)


def _est_text_width(text, font_size):
    """Conservative rendered-width estimate shared by the fit tests.

    Wide (fullwidth/CJK) glyphs count as 1em, spaces as 0.35em and
    everything else as 0.65em — the same factors the fix must use.
    """
    import unicodedata as _ud
    units = 0.0
    for ch in text:
        if ch == " ":
            units += 0.35
        elif _ud.east_asian_width(ch) in ("W", "F"):
            units += 1.0
        else:
            units += 0.65
    return font_size * units


def _text_sizes(svg):
    """Return [(x, font_size, text)] for every <text> element."""
    out = []
    for m in re.finditer(r'<text x="([\d.]+)"[^>]*font-size="([\d.]+)"[^>]*>([^<]*)</text>', svg):
        out.append((float(m.group(1)), float(m.group(2)), m.group(3)))
    return out


class TestTextFitsCanvas(unittest.TestCase):
    """#4: max-length name/motto must not overflow the drawing area."""

    LONG = {**BASE, "name": "A" * 30, "motto": "M" * 60}

    def _by_text(self, svg, needle):
        for x, fs, text in _text_sizes(svg):
            if needle in text:
                return x, fs, text
        self.fail(f"text {needle!r} not found in {svg[:200]}")

    def test_crest_top_name_fits(self):
        svg = build_svg({**self.LONG, "layout": "crest-top"})
        _, fs, text = self._by_text(svg, "A" * 30)
        self.assertLessEqual(_est_text_width(text, fs), 920)
        self.assertLess(fs, 88)

    def test_crest_top_ribbon_motto_fits_ribbon(self):
        svg = build_svg({**self.LONG, "layout": "crest-top"})
        _, fs, text = self._by_text(svg, "M" * 60)
        # ribbon is 620 wide; keep a padding margin inside it
        self.assertLessEqual(_est_text_width(text, fs), 588)
        self.assertLess(fs, 40)

    def test_text_only_name_and_motto_fit(self):
        svg = build_svg({**self.LONG, "layout": "text-only"})
        _, fs, text = self._by_text(svg, "A" * 30)
        self.assertLessEqual(_est_text_width(text, fs), 920)
        _, fs, text = self._by_text(svg, "M" * 60)
        self.assertLessEqual(_est_text_width(text, fs), 920)

    def test_crest_left_name_and_motto_fit_remaining_width(self):
        svg = build_svg({**self.LONG, "layout": "crest-left"})
        x, fs, text = self._by_text(svg, "A" * 30)
        self.assertLessEqual(x + _est_text_width(text, fs), 980)
        x, fs, text = self._by_text(svg, "M" * 60)
        self.assertLessEqual(x + _est_text_width(text, fs), 980)

    def test_wide_characters_fit(self):
        svg = build_svg({**BASE, "layout": "text-only", "name": "将" * 30, "motto": ""})
        _, fs, text = self._by_text(svg, "将" * 30)
        self.assertLessEqual(_est_text_width(text, fs), 920)

    def test_short_text_keeps_base_sizes(self):
        svg = build_svg(BASE)  # crest-top, name 'Maguro', motto 'Fresh Ideas'
        _, fs, _ = self._by_text(svg, "Maguro")
        self.assertEqual(fs, 88)
        _, fs, _ = self._by_text(svg, "Fresh Ideas")
        self.assertEqual(fs, 40)


@unittest.skipUnless(shutil.which("node"), "node が無い環境では JS 試験をしない")
class TestJsTextFits(unittest.TestCase):
    LONG = {**BASE, "name": "A" * 30, "motto": "M" * 60}

    def test_js_crest_top_name_and_ribbon_motto_fit(self):
        svg = _run_js_build_svg({**self.LONG, "layout": "crest-top"})
        sizes = _text_sizes(svg)
        name = [t for t in sizes if "A" * 30 in t[2]][0]
        motto = [t for t in sizes if "M" * 60 in t[2]][0]
        self.assertLessEqual(_est_text_width(name[2], name[1]), 920)
        self.assertLessEqual(_est_text_width(motto[2], motto[1]), 588)

    def test_js_crest_left_text_fits(self):
        svg = _run_js_build_svg({**self.LONG, "layout": "crest-left"})
        for x, fs, text in _text_sizes(svg):
            if "A" * 30 in text or "M" * 60 in text:
                self.assertLessEqual(x + _est_text_width(text, fs), 980)


def _run_js_page_harness():
    """Run index.html's whole inline script under a minimal DOM stub."""
    import tempfile
    html = (ROOT / "index.html").read_text(encoding="utf-8")
    start = html.index("<script>") + len("<script>")
    end = html.index("</script>")
    page = html[start:end]
    stub = """
const __elements={};
function __makeEl(id){return {id:id,value:'',checked:false,innerHTML:'',textContent:'',files:[],dataset:{},addEventListener:function(){},click:function(){}};}
const document={getElementById:function(id){return __elements[id]||(__elements[id]=__makeEl(id));},
  querySelectorAll:function(){return[];},createElement:function(){return __makeEl('anon');}};
const localStorage={getItem:function(){return null;},setItem:function(){},removeItem:function(){}};
"""
    harness = """
const __results={};
const __valid={name:'Maguro',motto:'Fresh Ideas',crest:'shield',style:'classic',layout:'crest-top',
  primary:'#132c45',accent:'#c9a227',text_color:'#17212b',background:'#ffffff',size:512};
// #5: a transparent background must not destroy the colour in the input.
$('background').value='#aabbcc';$('transparent').checked=false;
restore(Object.assign({},__valid,{background:'transparent'}));
__results.bgAfterTransparent=$('background').value;
__results.transparentChecked=$('transparent').checked;
restore(Object.assign({},__valid,{background:'#112233'}));
__results.bgAfterHex=$('background').value;
__results.transparentAfterHex=$('transparent').checked;
// #6: inputs the Python core rejects must be rejected here too.
const __bad={notObject:[1,2],nullSpec:null,wrongFormat:Object.assign({},__valid,{format:'other.v1'}),
  emptyName:Object.assign({},__valid,{name:'  '}),longName:Object.assign({},__valid,{name:'x'.repeat(31)}),
  controlName:Object.assign({},__valid,{name:'Mag\\x01uro'}),longMotto:Object.assign({},__valid,{motto:'x'.repeat(61)}),
  badCrest:Object.assign({},__valid,{crest:'diamond'}),badStyle:Object.assign({},__valid,{style:'neon'}),
  badLayout:Object.assign({},__valid,{layout:'crest-bottom'}),badColour:Object.assign({},__valid,{primary:'red'}),
  badBackground:Object.assign({},__valid,{background:'#12345'}),sizeZero:Object.assign({},__valid,{size:0}),
  sizeTooBig:Object.assign({},__valid,{size:2049}),sizeString:Object.assign({},__valid,{size:'512'}),
  sizeFraction:Object.assign({},__valid,{size:512.5})};
__results.rejected={};
for(const k of Object.keys(__bad)){const before=$('name').value;
  try{restore(__bad[k]);__results.rejected[k]='NOT_REJECTED';}
  catch(e){__results.rejected[k]=e.message;}
  __results.rejected[k+'_nameKept']=($('name').value===before);}
console.log(JSON.stringify(__results));
"""
    with tempfile.NamedTemporaryFile("w", suffix=".js", delete=False, encoding="utf-8") as fh:
        fh.write(stub + page + harness)
        path = fh.name
    out = subprocess.run(["node", path], capture_output=True, text=True, timeout=20)
    if out.returncode != 0:
        raise AssertionError(f"node failed: {out.stderr}")
    return json.loads(out.stdout.strip().splitlines()[-1])


@unittest.skipUnless(shutil.which("node"), "node が無い環境では JS 試験をしない")
class TestJsRestore(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.results = _run_js_page_harness()

    def test_transparent_background_preserves_colour_input(self):
        self.assertEqual(self.results["bgAfterTransparent"], "#aabbcc")
        self.assertTrue(self.results["transparentChecked"])

    def test_hex_background_still_applies(self):
        self.assertEqual(self.results["bgAfterHex"], "#112233")
        self.assertFalse(self.results["transparentAfterHex"])

    def test_invalid_specs_rejected_with_reason(self):
        for key, outcome in self.results["rejected"].items():
            if key.endswith("_nameKept"):
                continue
            with self.subTest(case=key):
                self.assertNotEqual(outcome, "NOT_REJECTED", f"{key} was accepted")
                self.assertTrue(outcome, "rejection must carry a reason")

    def test_rejected_restore_does_not_mutate_fields(self):
        for key, kept in self.results["rejected"].items():
            if key.endswith("_nameKept"):
                with self.subTest(case=key):
                    self.assertTrue(kept)


class TestExtensionSaveHandling(unittest.TestCase):
    """Qt が無い環境でも検証できるよう、extension.py の構造を見る。"""

    @classmethod
    def setUpClass(cls):
        cls.tree = ast.parse((ROOT / "atelier_extension" / "emblem_designer" / "extension.py").read_text(encoding="utf-8"))
        cls.funcs = {}
        for node in ast.walk(cls.tree):
            if isinstance(node, ast.ClassDef) and node.name == "EmblemDialog":
                for item in node.body:
                    if isinstance(item, ast.FunctionDef):
                        cls.funcs[item.name] = item

    def _in_try(self, func_name, predicate):
        func = self.funcs[func_name]
        for node in ast.walk(func):
            if isinstance(node, ast.Try):
                for sub in ast.walk(node):
                    if predicate(sub):
                        return True
        return False

    def test_svg_write_inside_try(self):
        ok = self._in_try("_save_svg", lambda n: isinstance(n, ast.Call)
                          and isinstance(n.func, ast.Attribute) and n.func.attr == "write_text")
        self.assertTrue(ok, "SVG write_text must be inside try in _save_svg")

    def test_svg_save_failure_warns(self):
        func = self.funcs["_save_svg"]
        src = ast.dump(func)
        self.assertIn("QMessageBox", src)

    def test_png_save_result_checked_and_warns_on_failure(self):
        func = self.funcs["_save_png"]
        # img.save(...) must appear as a checked condition (inside an If test / not / assignment compared)
        checked = False
        for node in ast.walk(func):
            if isinstance(node, ast.If):
                for sub in ast.walk(node.test):
                    if isinstance(sub, ast.Call) and isinstance(sub.func, ast.Attribute) and sub.func.attr == "save":
                        checked = True
        self.assertTrue(checked, "PNG img.save() result must be checked in _save_png")
        # a warning must be reachable from _save_png failure handling
        self.assertIn("QMessageBox", ast.dump(func))


if __name__ == "__main__":
    unittest.main()
