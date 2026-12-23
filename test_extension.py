"""AtelIer 拡張の試験。拡張の形、ダイアログでエンブレムが作れること、本体の置き場読み込みで登録できること"""
import json
import os
import shutil
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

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

    def test_enter_in_a_field_presses_no_button(self):
        """欄で Enter を押しただけで、置いて閉じたり保存の窓が開いたりしない"""
        app = _app()
        from PySide6.QtCore import Qt
        from PySide6.QtTest import QTest
        from PySide6.QtWidgets import QFileDialog
        from unittest import mock
        self.dlg.show()
        self.dlg.name.setFocus()
        app.processEvents()
        with mock.patch.object(QFileDialog, "getSaveFileName", return_value=("", "")) as asked:
            QTest.keyClick(self.dlg.name, Qt.Key_Return)
        asked.assert_not_called()

    def test_long_reason_does_not_widen_the_window(self):
        app = _app()
        self.dlg.show()
        app.processEvents()
        width = self.dlg.sizeHint().width()
        self.dlg.primary.setText("長い値" * 60)
        self.assertLessEqual(self.dlg.sizeHint().width(), width)

    def test_reasons_are_in_the_words_of_the_window(self):
        for field, value, said in ((self.dlg.name, "", "名前を入れてください"),
                                   (self.dlg.motto, "あ" * 61, "モットーは 60 文字以内にしてください"),
                                   (self.dlg.accent, "#12", "アクセント色は #RRGGBB の形で入れてください")):
            before = field.text()
            field.setText(value)
            self.assertEqual(self.dlg.status.text(), said)
            field.setText(before)

    def test_broken_core_is_told_to_the_user(self):
        """emblem_core が無いときに、メニューを押して何も起きないままにしない"""
        from unittest import mock
        from emblem_designer import extension
        win = QMainWindow()
        extension.EXTENSION.attach(win)
        with mock.patch.object(extension, "load_core", side_effect=ImportError("emblem_core.py が見つかりません")), \
                mock.patch.object(extension.QMessageBox, "warning") as warned:
            win.emblem_designer_menu.actions()[0].trigger()
        warned.assert_called_once()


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
