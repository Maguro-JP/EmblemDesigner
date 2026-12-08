# emblem-core 仕様

EmblemDesignerの紋章仕様 `emblemdesigner.emblem.v1` の定義です。`emblem_core.py` が唯一の正規実装で、ブラウザーの `index.html` はプレビュー用に同じ計算を再実装しています。

## 仕様フィールド

| フィールド | 型 | 既定値 | 備考 |
| --- | --- | --- | --- |
| `format` | 文字列 | `emblemdesigner.emblem.v1` | 省略可。指定する場合はこの値でなければならない |
| `name` | 文字列 | （必須） | 1〜30文字。ワードマーク。制御文字は不可 |
| `motto` | 文字列 | `""` | 0〜60文字。`crest-top` ではリボンに表示し、`crest-left` / `text-only` では平文、`crest-only` では表示しない |
| `crest` | 文字列 | `shield` | `shield` / `crest` / `circle-badge` / `laurel` / `star` |
| `style` | 文字列 | `classic` | `classic` / `modern` / `minimal` / `vintage` |
| `primary` | 文字列 | `#132c45` | `#RRGGBB` |
| `accent` | 文字列 | `#c9a227` | `#RRGGBB` |
| `text_color` | 文字列 | `#17212b` | `#RRGGBB` |
| `background` | 文字列 | `#ffffff` | `#RRGGBB` または `transparent` |
| `layout` | 文字列 | `crest-top` | `crest-top` / `crest-left` / `crest-only` / `text-only` |
| `size` | 整数 | `512` | 128〜2048 |

## イニシャル

`initials(name)` は、ラテン文字の名前では最初の2単語の頭文字を大文字で返します（`Maguro JP` → `MJ`）。非ラテン文字の名前では最初の1文字をそのまま使います（`佐藤` → `佐`）。

## 紋章形

座標系は `viewBox="0 0 1000 1000"` です。

- `shield`: 上辺が平らで下部が一点にすぼまる盾のパス。
- `crest`: 盾を少し下げ、その上に5点の星を置いたクレスト。
- `circle-badge`: 外円とアクセント色の内側リングを持つ二重円バッジ。
- `laurel`: 中央の円盤と、その両側に弧状に並ぶ葉の楕円で作る月桂樹。様式化した近似表現です。
- `star`: 外半径と内半径（外の45%）の5点星ポリゴン。

## スタイル

- `classic`: メインカラーで塗り、アクセント色の枠線。
- `modern`: メインカラーのフラットな塗りのみ。
- `minimal`: 塗りなし、メインカラーの枠線のみ。イニシャルもメインカラー。
- `vintage`: メインカラーで塗り、アクセント色の枠線に加えて、0.86倍の輪郭を重ねた二重の枠線。

## レイアウト

- `crest-top`: 紋章を上（中心 500, 360、半径 260）、名前を下、モットーをリボンに載せる。
- `crest-left`: 紋章を左（中心 280, 500、半径 240）、名前とモットーを右に並べる。モットーはリボンなしの平文。
- `crest-only`: 紋章のみ（中心 500, 500、半径 340）。
- `text-only`: 紋章なし。名前とモットーのみを中央に表示する。

## 検証とエスケープ

`validate_spec` は、不正な仕様を `EmblemError`（`ValueError`）で拒否します。仕様に無いキー（タイプミス含む）も拒否します。テキストは `xml.sax.saxutils.escape` でエスケープされ、SVGにスクリプトやイベントハンドラーは含まれません。サーバーは `POST /api/emblem?format=svg` で同じ検証を通した正規SVGだけを返します。
