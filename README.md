# EmblemDesigner

名前とモットーから紋章（エンブレム）を生成する独立ツールです。今できるのは、盾・クレスト・サークルバッジ・月桂樹・スターの紋章形にイニシャルを入れ、SVGで書き出すことです。モットーは「紋章が上」のレイアウトではリボンに載せ、それ以外のレイアウトでは平文で表示し、「紋章のみ」では表示しません。

LogoDesignerがロゴ全般を扱うのに対し、EmblemDesignerは紋章形式に特化しています。ロゴが必要ならLogoDesigner、盾やバッジ、月桂樹の紋章が必要ならEmblemDesignerを使ってください。

## AtelIer の拡張として使う

AtelIer の拡張としても使えます。AtelIer は道具だけを持ち、この拡張は同梱していません。AtelIer の「ヘルプ」→「拡張（各 Designer）」から入れるか、PowerShell で次を実行すると、拡張の置き場（`C:\ProgramData\AtelIer\extensions\EmblemDesigner\`）へ入ります。

```powershell
.\atelier_extension\install.ps1
```

AtelIer を起動すると「エンブレムデザイン」のメニューが出て、エンブレムを作るダイアログでプレビューを見ながら SVG / PNG で保存できます。

### 開発の分担

エンブレムの作り込みは、このリポジトリだけで育てます。AtelIer には入れません（AtelIer は道具だけを持ちます）。

## 起動方法

Python 3.10以降があれば、追加パッケージ不要です。

```bash
python server.py
```

`http://127.0.0.1:8768/` を開き、名前とモットー、紋章の形、スタイル、色を入力してSVGまたはPNGを書き出します。

## API

`POST /api/emblem?format=svg`

```json
{"name":"Maguro","motto":"Fresh Ideas","crest":"shield","style":"classic","primary":"#132c45","accent":"#c9a227","text_color":"#17212b","background":"#ffffff","layout":"crest-top","size":512}
```

レスポンスはSVGファイルです。名前の空文字・長さ超過、不正な色、未知の紋章形・スタイル・レイアウト、範囲外のサイズは拒否します。サーバーはlocalhostのみで待ち受けます。仕様の詳細は `docs/emblem-core.md` を参照してください。

## 現在の限界

これは「紋章形のSVG生成」です。AIによる画像生成、フォントの埋め込み、サーバー側でのPNG生成は未実装です。PNGはブラウザーでSVGから書き出します。月桂樹は様式化した近似表現で、植物学的に正確な描写ではありません。フォントは閲覧環境のシステムフォントに依存します。完成したブランドの紋章として使う前に、表示と印刷で確認してください。

次は共通の紋章形式を他のDesignerツールと共有し、CharacterDesignerの人物やFashionDesignerの衣服と組み合わせたバッジ・ワッペンへの展開を検討します。

## 検証

```bash
python -m unittest discover -v
```

仕様の正規化、イニシャル、色・サイズの検証、紋章形・レイアウト・スタイルの違い、テキストのエスケープ、透明背景に加え、サーバーのエラー形式（`test_server.py`）、ブラウザープレビューと Python 核の一致（`test_browser_parity.py`、Node が必要）、AtelIer 拡張（`test_extension.py`、PySide6 が無い環境ではスキップ）を検証します。ブラウザーでの見た目と印刷は別途確認が必要です。

現在の版は v1.2.1 です（`VERSION`、`pyproject.toml`、`CHANGELOG.md` の版番号を一致させています）。
