# CHANGELOG

## v1.2.0 — 2026-12-06

- ブラウザープレビュー（`index.html`）と Python 核（`emblem_core.py`）の食い違いを直した: 全角判定の正規表現がラテン文字まで全角扱いしていた問題、検証が正規化結果を返さず未正規化の入力をそのまま描いていた問題（`TRANSPARENT` で透明にならない等）、イニシャル長を UTF-16 長で判定していた問題、座標の丸め方式（0.125 等の境界値）の相違。
- SVG保存で、サーバーが検証エラー等を返したときに「接続できなかった」と誤報してブラウザー生成の SVG を黙って保存していた問題を直した。代替保存は接続自体に失敗したときだけ行う。
- JSON保存がファイルを作らず localStorage だけに書いていた問題を直し、JSONファイルをダウンロードするようにした（JSON読み込みと対になった）。同じファイルの再選択が無反応になる問題、壊れた保存データが無言で握り潰されていた問題も直した。
- レイアウト表示「紋章の上に名前」が実装と逆だったため「紋章が上（名前は下）」に直し、モットーの説明を「紋章が上のときリボンに表示」に直した。
- `server.py` のエラー形式を API では JSON に統一した: 空ボディは 400、大きすぎるボディだけ 413。実装側の例外は 400 に化けさせず、記録して 500 を返すようにした。ハンドラに 30 秒の時間制限を付けた。
- `emblem_core.validate_spec` が仕様に無いキーを黙って捨てていた問題を直し、拒否するようにした。使われていない `_polygon_points` を削除した。
- 版番号の置き場を追加した: `VERSION` と `pyproject.toml`（どちらも 1.2.0 で CHANGELOG と一致）。
- 試験を追加した: `test_server.py`（サーバーのエラー形式と状態コード）、`test_browser_parity.py`（ブラウザーと核の一致、Node が必要）、未知キーの拒否と死んだコードの削除の回帰試験。README の検証手順を全試験（`unittest discover`）に更新した。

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
