"""AtelIer 拡張の試験。拡張の形、ダイアログでエンブレムが作れること、本体の置き場読み込みで登録できること"""
import json
import os
import shutil
import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "atelier_extension"))

try:
    from PySide6.QtWidgets import QApplication, QMainWindow
    HAS_QT = True
except ImportError:
    HAS_QT = False


def _app():
    return QApplication.instance() or QApplication([])


@unittest.skipUnless(HAS_QT, "PySide6 が無い環境では拡張の試験をしない")
class ExtensionShapeTest(unittest.TestCase):
    def test_manifest_and_object(self):
        spec = json.loads((ROOT / "atelier_extension" / "extension.json").read_text(encoding="utf-8"))
        self.assertEqual(spec["module"], "emblem_designer.extension")
        self.assertEqual(spec["attr"], "EXTENSION")
        from emblem_designer.extension import EXTENSION
        self.assertEqual(EXTENSION.name, "emblem-designer")
        self.assertTrue(callable(EXTENSION.attach))

    def test_attach_adds_menu(self):
        _app()
        from emblem_designer.extension import EXTENSION
        win = QMainWindow()
        EXTENSION.attach(win)
        titles = [a.text() for a in win.menuBar().actions()]
        self.assertIn("エンブレムデザイン", titles)


@unittest.skipUnless(HAS_QT, "PySide6 が無い環境では拡張の試験をしない")
class DialogTest(unittest.TestCase):
    def setUp(self):
        _app()
        from emblem_designer.extension import EmblemDialog
        self.dlg = EmblemDialog()

    def test_default_svg_builds(self):
        svg = self.dlg.current_svg()
        self.assertIn("<svg", svg)
        self.assertIn("Maguro", svg)

    def test_empty_name_is_an_error(self):
        self.dlg.name.setText("")
        # core は拡張がファイルの場所から読むため、例外のクラスは import した物と別物になる。ValueError として見る
        with self.assertRaises(ValueError):
            self.dlg.current_svg()
        self.assertNotEqual(self.dlg.status.text(), "")


    def test_saves_valid_svg_and_png(self):
        from PySide6.QtGui import QImage
        from PySide6.QtSvg import QSvgRenderer
        module = "emblem_designer.extension"
        with TemporaryDirectory() as d, patch(f"{module}.QMessageBox.warning") as warn:
            for suffix in ("svg", "png"):
                with self.subTest(suffix=suffix):
                    target = Path(d) / f"前の紋章.{suffix}"
                    target.write_bytes(b"previous")
                    with patch(f"{module}.QFileDialog.getSaveFileName", return_value=(str(target), "")):
                        getattr(self.dlg, "_save_" + suffix)()
                    if suffix == "svg":
                        self.assertTrue(QSvgRenderer(str(target)).isValid())
                    else:
                        img = QImage(str(target))
                        self.assertFalse(img.isNull())
                        self.assertEqual(img.width(), self.dlg.size.value())
            warn.assert_not_called()

    def test_missing_directory_warns_for_either_format(self):
        module = "emblem_designer.extension"
        for suffix in ("svg", "png"):
            with self.subTest(suffix=suffix), TemporaryDirectory() as d:
                target = Path(d) / "missing" / f"emblem.{suffix}"
                with patch(f"{module}.QFileDialog.getSaveFileName", return_value=(str(target), "")), \
                     patch(f"{module}.QMessageBox.warning") as warn:
                    getattr(self.dlg, "_save_" + suffix)()
                warn.assert_called_once()
                self.assertIn(suffix.upper(), warn.call_args.args[1])
                self.assertFalse(target.exists())

    @unittest.skipUnless(sys.platform.startswith("linux"), "ファイルサイズの上限を使うLinux試験")
    def test_failed_overwrite_keeps_old_file(self):
        script = """
import resource, signal, sys
from pathlib import Path
from unittest.mock import patch
from PySide6.QtWidgets import QApplication
from emblem_designer.extension import EmblemDialog
app = QApplication([])
dialog = EmblemDialog()
target = Path(sys.argv[1])
signal.signal(signal.SIGXFSZ, signal.SIG_IGN)
resource.setrlimit(resource.RLIMIT_FSIZE, (64, 64))
with patch("emblem_designer.extension.QFileDialog.getSaveFileName", return_value=(str(target), "")), \
     patch("emblem_designer.extension.QMessageBox.warning") as warn:
    getattr(dialog, "_save_" + target.suffix[1:])()
    assert warn.call_count == 1, warn.call_args_list
"""
        for suffix in ("svg", "png"):
            with self.subTest(suffix=suffix), TemporaryDirectory() as d:
                target = Path(d) / f"前の紋章.{suffix}"
                old = b"previous emblem already saved"
                target.write_bytes(old)
                proc = subprocess.run(
                    [sys.executable, "-c", script, str(target)],
                    env={**os.environ, "PYTHONPATH": str(ROOT / "atelier_extension")},
                    capture_output=True, text=True, timeout=20,
                )
                self.assertEqual(target.read_bytes(), old)
                self.assertEqual(proc.returncode, 0, proc.stderr)
                self.assertEqual(list(Path(d).iterdir()), [target])


class DropInLoadTest(unittest.TestCase):
    """本体（AtelIer）の load_dropins で、インストールした形のフォルダが登録できること"""

    def test_loads_through_atelier(self):
        atelier_home = os.environ.get("ATELIER_HOME", str(ROOT.parent / "AtelIer-work"))
        if not (Path(atelier_home) / "atelier" / "extensions.py").is_file():
            self.skipTest("AtelIer のソースが近くに無い")
        sys.path.insert(0, atelier_home)
        from atelier import extensions
        with TemporaryDirectory() as d:
            dst = Path(d) / "EmblemDesigner"
            shutil.copytree(ROOT / "atelier_extension", dst)
            shutil.copy2(ROOT / "emblem_core.py", dst / "emblem_core.py")
            names = extensions.load_dropins(Path(d))
            self.assertIn("emblem-designer", names)
            self.assertIn("emblem-designer", [e.name for e in extensions.registered()])


@unittest.skipUnless(HAS_QT, "PySide6 が無い環境では拡張の試験をしない")
class PlaceOnCanvasTest(unittest.TestCase):
    def press(self, widget):
        from PySide6.QtWidgets import QPushButton
        next(b for b in widget.findChildren(QPushButton) if b.text() == "キャンバスに置く").click()

    def test_the_picture_goes_to_the_canvas(self):
        """置く口（place_svg）のある AtelIer では、作った絵がそのまま届いて窓が閉じる。口の無い前の版では、押せない物を出さない"""
        _app()
        from emblem_designer.extension import EmblemDialog

        class Window(QMainWindow):
            got = []

            def place_svg(self, svg, name):
                self.got.append((svg, name))
                return True
        win = Window()
        dlg = EmblemDialog(win)
        self.press(dlg)
        self.assertEqual(win.got, [(dlg.current_svg(), "エンブレム")])
        self.assertEqual(dlg.result(), EmblemDialog.Accepted)
        old = QMainWindow()
        with self.assertRaises(StopIteration):
            self.press(EmblemDialog(old))


if __name__ == "__main__":
    unittest.main()
