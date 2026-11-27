# CHANGELOG

## v1.1.0 — 2026-11-27

- AtelIer の拡張を追加（`atelier_extension/`）。AtelIer の拡張の置き場に入れると、「エンブレムデザイン」のメニューからエンブレムを作るダイアログが開き、プレビューを見ながら SVG / PNG で保存できる。生成は `emblem_core.py` をそのまま使う。
- `atelier_extension/install.ps1` を追加：拡張一式と `emblem_core.py` を `C:\ProgramData\AtelIer\extensions\EmblemDesigner\` へ入れる。
- `test_extension.py` を追加：拡張の形、ダイアログの生成、本体の置き場読み込み（load_dropins）での登録のテスト。

## v1.0.0 — 2026-11-24

EmblemDesignerの最初の完成版です。

- 紋章仕様 `emblemdesigner.emblem.v1` を追加しました。名前、モットー、紋章形（シールド / クレスト / サークルバッジ / 月桂樹 / スター）、スタイル（クラシック / モダン / ミニマル / ヴィンテージ）、レイアウト、色、サイズを指定できます。
- `emblem_core.py` を追加しました。仕様の検証、イニシャルの算出、SVGの生成を標準ライブラリのみで行います。
- `server.py` を追加しました。`http://127.0.0.1:8768/` で待ち受け、`POST /api/emblem?format=svg` で正規SVGを返します。
- `index.html` を追加しました。日本語UI、ライブプレビュー、プリセット、SVG保存、ブラウザーでのPNG出力、JSONの保存・読み込み、SVGのコピーに対応します。
- `test_emblem_core.py` を追加しました。検証、イニシャル、SVG出力を21件のテストで確認します。
- `docs/emblem-core.md` と `docs/integration.md` を追加しました。LogoDesignerとの違いと、他のDesignerツールとの連携方法を記載しています。
