"""EmblemDesigner を AtelIer の拡張として付ける（atelier/extensions.py の口）。

本体はこのパッケージを読まない。拡張の置き場（ProgramData\\AtelIer\\extensions\\EmblemDesigner\\）に
extension.json と一緒に置かれ、本体の窓に「エンブレムデザイン」のメニューと、エンブレムを作るダイアログを足す。
エンブレムの生成は EmblemDesigner 本体の emblem_core（検証と SVG 生成、標準ライブラリのみ）を使う。
このファイルは AtelIer の中で動くので、画面には AtelIer と同じ PySide6 を使う。
"""
from __future__ import annotations

import importlib.util
import re
import sys
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtGui import QAction, QImage, QPainter, QPixmap
from PySide6.QtSvg import QSvgRenderer
from PySide6.QtWidgets import (QComboBox, QDialog, QFileDialog, QFormLayout, QHBoxLayout,
                               QLabel, QLineEdit, QMenu, QMessageBox, QPushButton, QSizePolicy,
                               QSpinBox, QVBoxLayout)

MENU = "エンブレムデザイン"

CREST_LABELS = (("shield", "盾（シールド）"), ("crest", "クレスト"), ("circle-badge", "サークルバッジ"),
                ("laurel", "月桂樹"), ("star", "スター"))
STYLE_LABELS = (("classic", "クラシック"), ("modern", "モダン"), ("minimal", "ミニマル"), ("vintage", "ヴィンテージ"))
LAYOUT_LABELS = (("crest-top", "紋章上"), ("crest-left", "紋章左"), ("crest-only", "紋章のみ"), ("text-only", "文字のみ"))


def load_core():
    """emblem_core を探して読む。置き場に一緒に入れた物（インストール時）を先に、
    無ければこのリポジトリの根の物（開発時）を使う"""
    here = Path(__file__).resolve()
    candidates = [here.parent / "emblem_core.py",              # パッケージの中（AtelIer 同梱のとき）
                  here.parents[1] / "emblem_core.py",          # 拡張の置き場 / atelier_extension の直下
                  here.parents[2] / "emblem_core.py"]          # リポジトリの根
    for path in candidates:
        if path.is_file():
            spec = importlib.util.spec_from_file_location("emblem_designer_core", path)
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            return mod
    raise ImportError("emblem_core.py が見つかりません")


FIELD_LABELS = {"name": "名前", "motto": "モットー", "primary": "メイン色", "accent": "アクセント色",
                "text_color": "文字色", "background": "背景色"}
REASONS = ((r"must not be empty", "を入れてください"),
           (r"must be at most (\d+) characters", r"は \1 文字以内にしてください"),
           (r"must not contain control characters", "に使えない文字（改行やタブなど）が入っています"),
           (r"must be a #RRGGBB colour", "は #RRGGBB の形で入れてください"))


def reason(error: Exception) -> str:
    """emblem_core の理由の文（英語。API の利用者向け）を、この窓の欄の名前と日本語にする"""
    field, _, rest = str(error).partition(" ")
    for pattern, said in REASONS:
        if field in FIELD_LABELS and re.fullmatch(pattern, rest):
            return FIELD_LABELS[field] + re.sub(pattern, said, rest)
    return str(error)


class EmblemDialog(QDialog):
    """エンブレムの仕様を選び、プレビューを見て、SVG / PNG で保存するダイアログ"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.core = load_core()
        self.setWindowTitle("エンブレムを作る")
        self.name = QLineEdit("Maguro")
        self.motto = QLineEdit("")
        self.crest = self._combo(CREST_LABELS)
        self.style = self._combo(STYLE_LABELS)
        self.layout = self._combo(LAYOUT_LABELS)
        self.primary = QLineEdit("#132c45")
        self.accent = QLineEdit("#c9a227")
        self.text_color = QLineEdit("#17212b")
        self.background = QLineEdit("#ffffff")
        self.size = QSpinBox()
        self.size.setRange(128, 2048)
        self.size.setValue(512)
        form = QFormLayout()
        form.addRow("名前", self.name)
        form.addRow("モットー", self.motto)
        form.addRow("紋章の形", self.crest)
        form.addRow("スタイル", self.style)
        form.addRow("レイアウト", self.layout)
        form.addRow("メイン色 (#RRGGBB)", self.primary)
        form.addRow("アクセント色", self.accent)
        form.addRow("文字色", self.text_color)
        form.addRow("背景色（transparent で透明）", self.background)
        form.addRow("大きさ", self.size)
        self.preview = QLabel()
        self.preview.setAlignment(Qt.AlignCenter)
        self.preview.setMinimumSize(320, 320)
        self.status = QLabel("")
        # 長い値を入れたときの理由の文で、窓が画面より広がらないようにする
        self.status.setTextFormat(Qt.PlainText)
        self.status.setWordWrap(True)
        self.status.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
        save_svg = QPushButton("SVGで保存…")
        save_png = QPushButton("PNGで保存…")
        close = QPushButton("閉じる")
        save_svg.clicked.connect(self._save_svg)
        save_png.clicked.connect(self._save_png)
        close.clicked.connect(self.accept)
        row = QHBoxLayout()
        if hasattr(parent, "place_svg"):   # AtelIer 0.1.513 から
            place = QPushButton("キャンバスに置く")
            place.clicked.connect(self._place_on_canvas)
            row.addWidget(place)
        row.addWidget(save_svg)
        row.addWidget(save_png)
        row.addStretch(1)
        row.addWidget(close)
        lay = QVBoxLayout(self)
        lay.addLayout(form)
        lay.addWidget(self.preview)
        lay.addWidget(self.status)
        lay.addLayout(row)
        # 欄で Enter を押しただけで、置いて閉じたり保存の窓が開いたりしないようにする
        for button in self.findChildren(QPushButton):
            button.setAutoDefault(False)
        for w in (self.name, self.motto, self.primary, self.accent, self.text_color, self.background):
            w.textChanged.connect(self._refresh)
        for w in (self.crest, self.style, self.layout):
            w.currentIndexChanged.connect(self._refresh)
        self.size.valueChanged.connect(self._refresh)
        self._refresh()

    @staticmethod
    def _combo(labels):
        box = QComboBox()
        for key, label in labels:
            box.addItem(label, key)
        return box

    def spec(self) -> dict:
        """今の入力を仕様 dict にする（検証は core が行う）"""
        return {"name": self.name.text(), "motto": self.motto.text(),
                "crest": self.crest.currentData(), "style": self.style.currentData(),
                "layout": self.layout.currentData(), "primary": self.primary.text(),
                "accent": self.accent.text(), "text_color": self.text_color.text(),
                "background": self.background.text(), "size": self.size.value()}

    def current_svg(self) -> str:
        """今の入力でエンブレムの SVG を作る。入力が不正なら core のエラーをそのまま上げる"""
        return self.core.build_svg(self.core.validate_spec(self.spec()))

    def _refresh(self):
        try:
            svg = self.current_svg()
        except Exception as e:   # noqa: BLE001  入力の誤りはプレビューの代わりに理由を出す
            self.status.setText(reason(e))
            self.preview.setPixmap(QPixmap())
            return
        self.status.setText("")
        renderer = QSvgRenderer(svg.encode("utf-8"))
        pix = QPixmap(320, 320)
        pix.fill(Qt.transparent)
        p = QPainter(pix)
        renderer.render(p)
        p.end()
        self.preview.setPixmap(pix)

    def _place_on_canvas(self):
        """作った絵を、AtelIer のキャンバスの新しいレイヤーに置いて閉じる"""
        try:
            svg = self.current_svg()
        except Exception as e:   # noqa: BLE001
            QMessageBox.warning(self, "エンブレムを作れません", reason(e))
            return
        if self.parent().place_svg(svg, "エンブレム"):
            self.accept()

    def _save_svg(self):
        try:
            svg = self.current_svg()
        except Exception as e:   # noqa: BLE001
            QMessageBox.warning(self, "エンブレムを作れません", reason(e))
            return
        path, _ = QFileDialog.getSaveFileName(self, "SVGで保存", "emblem.svg", "SVG (*.svg)")
        if path:
            try:
                Path(path).write_text(svg, encoding="utf-8")
            except OSError as e:   # noqa: BLE001  保存の失敗は無言にせず利用者へ伝える
                QMessageBox.warning(self, "SVGを保存できません", str(e))
                return
            self.status.setText("SVG を保存しました")

    def _save_png(self):
        try:
            svg = self.current_svg()
            size = self.core.validate_spec(self.spec())["size"]
        except Exception as e:   # noqa: BLE001
            QMessageBox.warning(self, "エンブレムを作れません", reason(e))
            return
        path, _ = QFileDialog.getSaveFileName(self, "PNGで保存", "emblem.png", "PNG (*.png)")
        if path:
            try:
                renderer = QSvgRenderer(svg.encode("utf-8"))
                img = QImage(size, size, QImage.Format_ARGB32)
                img.fill(Qt.transparent)
                p = QPainter(img)
                renderer.render(p)
                p.end()
                if not img.save(path, "PNG"):
                    QMessageBox.warning(self, "PNGを保存できません",
                                        "PNGの書き込みに失敗しました")
                    return
            except Exception as e:   # noqa: BLE001  保存の失敗は無言にせず利用者へ伝える
                QMessageBox.warning(self, "PNGを保存できません", str(e))
                return
            self.status.setText("PNG を保存しました")


def _open_dialog(window) -> None:
    """窓を開く。emblem_core が無い・壊れているときも、押して何も起きないままにしない"""
    try:
        EmblemDialog(window).exec()
    except Exception as e:   # noqa: BLE001  開けない理由を利用者に伝える
        QMessageBox.warning(window, "エンブレムを作れません", str(e))


class EmblemExtension:
    name = "emblem-designer"

    def attach(self, window) -> None:
        menu = QMenu(MENU, window)
        act = QAction("エンブレムを作る…", window)
        act.setToolTip("名前と紋章の形・色からエンブレムを作り、SVG / PNG で保存します")
        act.triggered.connect(lambda _=False: _open_dialog(window))
        menu.addAction(act)
        window.menuBar().addMenu(menu)
        window.emblem_designer_menu = menu   # 窓に参照を持たせる（メニューが消えないように）


EXTENSION = EmblemExtension()
