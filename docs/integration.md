# 連携仕様

EmblemDesignerの紋章JSONは、他のDesignerツールと共有できる共通形式です。

## 形式

```json
{"format":"emblemdesigner.emblem.v1","name":"Maguro","motto":"Fresh Ideas","crest":"shield","style":"classic","primary":"#132c45","accent":"#c9a227","text_color":"#17212b","background":"#ffffff","layout":"crest-top","size":512}
```

`format` フィールドが形式を示します。`name`、`crest`、`style`、`primary`、`accent` は他のツールが読む最小の共通項目です。`motto` と `layout` はEmblemDesigner固有で、対応しないツールは無視してかまいません。

## 他のツールとの関係

- **LogoDesigner** (`logodesigner.logo.v1`): ロゴ全般。EmblemDesignerの `name` はLogoDesignerの `brand` に、`primary` / `accent` は色指定にそのまま対応します。紋章が必要な場合はEmblemDesigner、汎用ロゴの場合はLogoDesignerを使ってください。
- **FashionDesigner**: 衣服に付けるバッジやワッペンの原案として、EmblemDesignerのSVGを読み込めます。SVGはベクターのため、拡大しても劣化しません。
- **3DDesigner**: 紋章の輪郭を3Dメッシュ化する場合は、まずEmblemDesignerで形を決め、対応する輪郭JSONに変換してから `POST /api/mesh` に渡します。直接の変換は未実装です。
- **CharacterDesigner / AtelIer**: 紋章SVGは画像素材として取り込めます。取り込み後の編集は各ツールの範囲です。

## ファイルの受け渡し

- SVGは `POST /api/emblem?format=svg` のレスポンス、またはブラウザーの「SVG保存」で取得します。
- JSONはブラウザーの「JSON保存」で取得し、「JSON読み込み」で復元できます。設定は `localStorage` の `emblemdesigner:v1` にも保存されます。
