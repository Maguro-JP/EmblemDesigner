"""Tests for emblem_core: validation, initials and SVG output."""
import unittest

from emblem_core import EmblemError, build_svg, initials, validate_spec

BASE = {
    "name": "Maguro",
    "motto": "Fresh Ideas",
    "crest": "shield",
    "style": "classic",
    "primary": "#132c45",
    "accent": "#c9a227",
    "text_color": "#17212b",
    "background": "#ffffff",
    "layout": "crest-top",
    "size": 512,
}


class TestValidateSpec(unittest.TestCase):
    def test_defaults(self):
        spec = validate_spec({"name": "Maguro"})
        self.assertEqual(spec["format"], "emblemdesigner.emblem.v1")
        self.assertEqual(spec["crest"], "shield")
        self.assertEqual(spec["style"], "classic")
        self.assertEqual(spec["layout"], "crest-top")
        self.assertEqual(spec["size"], 512)
        self.assertEqual(spec["motto"], "")
        self.assertEqual(spec["background"], "#ffffff")

    def test_normalises_hex_and_transparent(self):
        spec = validate_spec({**BASE, "primary": "#AABBCC", "background": "Transparent"})
        self.assertEqual(spec["primary"], "#aabbcc")
        self.assertEqual(spec["background"], "transparent")

    def test_rejects_empty_and_long_name(self):
        with self.assertRaises(EmblemError):
            validate_spec({"name": "   "})
        with self.assertRaises(EmblemError):
            validate_spec({"name": "x" * 31})

    def test_rejects_long_motto(self):
        with self.assertRaises(EmblemError):
            validate_spec({**BASE, "motto": "x" * 61})

    def test_rejects_bad_hex(self):
        for field in ("primary", "accent", "text_color", "background"):
            with self.subTest(field=field):
                with self.assertRaises(EmblemError):
                    validate_spec({**BASE, field: "red"})
                with self.assertRaises(EmblemError):
                    validate_spec({**BASE, field: "#12345"})

    def test_rejects_unknown_values(self):
        for field, value in (
            ("crest", "diamond"),
            ("style", "neon"),
            ("layout", "crest-bottom"),
        ):
            with self.subTest(field=field):
                with self.assertRaises(EmblemError):
                    validate_spec({**BASE, field: value})

    def test_rejects_bad_size(self):
        for bad in (0, 127, 2049, "512", True, 512.5):
            with self.subTest(bad=bad):
                with self.assertRaises(EmblemError):
                    validate_spec({**BASE, "size": bad})

    def test_rejects_control_characters(self):
        with self.assertRaises(EmblemError):
            validate_spec({**BASE, "name": "Maguro\x01"})

    def test_rejects_wrong_format(self):
        with self.assertRaises(EmblemError):
            validate_spec({**BASE, "format": "logodesigner.logo.v1"})
        spec = validate_spec({**BASE, "format": "emblemdesigner.emblem.v1"})
        self.assertEqual(spec["format"], "emblemdesigner.emblem.v1")

    def test_rejects_non_object(self):
        with self.assertRaises(EmblemError):
            validate_spec(["Maguro"])


class TestInitials(unittest.TestCase):
    def test_single_word(self):
        self.assertEqual(initials("Maguro"), "M")

    def test_two_words(self):
        self.assertEqual(initials("Maguro JP"), "MJ")

    def test_non_latin_falls_back_to_first_character(self):
        self.assertEqual(initials("将史"), "将")


class TestBuildSvg(unittest.TestCase):
    def test_svg_structure(self):
        svg = build_svg(BASE)
        self.assertTrue(svg.startswith("<svg "))
        self.assertIn('xmlns="http://www.w3.org/2000/svg"', svg)
        self.assertIn('width="512" height="512"', svg)
        self.assertIn('viewBox="0 0 1000 1000"', svg)
        self.assertTrue(svg.endswith("</svg>"))
        self.assertNotIn("<script", svg)

    def test_escapes_name_text(self):
        svg = build_svg({**BASE, "name": "A<B>&\"C"})
        self.assertIn("A&lt;B&gt;&amp;", svg)
        self.assertNotIn("A<B>", svg)

    def test_each_crest_produces_svg(self):
        for crest in ("shield", "crest", "circle-badge", "laurel", "star"):
            with self.subTest(crest=crest):
                svg = build_svg({**BASE, "crest": crest})
                self.assertIn("<svg ", svg)
                self.assertIn("M", svg)  # initials
        # Crest forms are visibly distinct.
        svgs = {c: build_svg({**BASE, "crest": c}) for c in ("shield", "star", "circle-badge")}
        self.assertEqual(len(set(svgs.values())), 3)

    def test_layouts_differ(self):
        svgs = {layout: build_svg({**BASE, "layout": layout}) for layout in ("crest-top", "crest-left", "crest-only", "text-only")}
        self.assertEqual(len(set(svgs.values())), 4)
        self.assertNotIn("<path", svgs["text-only"])
        self.assertNotIn("<circle", svgs["text-only"])

    def test_transparent_background_has_no_background_rect(self):
        svg = build_svg({**BASE, "background": "transparent"})
        self.assertNotIn('<rect width="1000" height="1000"', svg)
        svg = build_svg(BASE)
        self.assertIn('<rect width="1000" height="1000" fill="#ffffff"/>', svg)

    def test_motto_ribbon_only_in_crest_top(self):
        svg = build_svg(BASE)
        self.assertIn("Fresh Ideas", svg)
        svg_left = build_svg({**BASE, "layout": "crest-left"})
        self.assertIn("Fresh Ideas", svg_left)
        # No ribbon rect in crest-left: the motto is plain text there.
        self.assertNotIn('height="84"', svg_left)

    def test_styles_differ(self):
        svgs = {style: build_svg({**BASE, "style": style}) for style in ("classic", "modern", "minimal", "vintage")}
        self.assertEqual(len(set(svgs.values())), 4)

    def test_invalid_spec_raises(self):
        with self.assertRaises(EmblemError):
            build_svg({**BASE, "primary": "not-a-colour"})


if __name__ == "__main__":
    unittest.main()


class TestUnknownKeys(unittest.TestCase):
    """D5: keys outside the spec must be rejected, not silently dropped."""

    def test_rejects_unknown_key(self):
        with self.assertRaises(EmblemError):
            validate_spec({**BASE, "primari": "#132c45"})

    def test_dead_polygon_helper_removed(self):  # D4
        import emblem_core
        self.assertFalse(hasattr(emblem_core, "_polygon_points"))
