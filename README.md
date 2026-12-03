# EmblemDesigner

名前とモットーから紋章（エンブレム）を生成する独立ツールです。今できるのは、盾・クレスト・サークルバッジ・月桂樹・スターの紋章形にイニシャルを入れ、モットーをリボンに載せてSVGで書き出すことです。

LogoDesignerがロゴ全般を扱うのに対し、EmblemDesignerは紋章形式に特化しています。ロゴが必要ならLogoDesigner、盾やバッジ、月桂樹の紋章が必要ならEmblemDesignerを使ってください。

## AtelIer の拡張として使う

AtelIer の拡張としても使えます。**この拡張は AtelIer 本体に同梱されています**（`atelier/bundled/` に核まで入った自己完結パッケージとして入り、AtelIer を起動するだけでメニューが出ます。同梱版が正で、このリポジトリの拡張と中身は同じです）。単体で入れ直す場合は、PowerShell で次を実行すると、拡張の置き場（`C:\ProgramData\AtelIer\extensions\EmblemDesigner\`）へ入ります。

```powershell
.\atelier_extension\install.ps1
```

AtelIer を起動すると「エンブレムデザイン」のメニューが出て、エンブレムを作るダイアログでプレビューを見ながら SVG / PNG で保存できます。

## 起動方法

Python 3.10以降があれば、追加パッケージ不要です。

```bash
python server.py
```

`http://127.0.0.1:8768/` を開き、名前とモットー、紋章の形、スタイル、色を入力してSVGまたはPNGを書き出します。「JSON保存」で設定ファイルをダウンロードし、「JSON読み込み」で別の端末でも設定を復元できます。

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
python -m unittest -v test_emblem_core.py
```

仕様の正規化、イニシャル、色・サイズの検証、紋章形・レイアウト・スタイルの違い、テキストのエスケープ、透明背景を検証します。ブラウザーでの見た目と印刷は別途確認が必要です。
