# PRTP_VWorldVeriOfficer

Unity を開く前に、スペースコロニーのモデル `colony.fbx` に付属する UTF-8 JSON
`colony.colony.json` を検証する CLI です。[境界仕様 v0.2](docs/format-spec.md)
に従い、生成来歴、座標系、モジュール、マテリアル、スポーン、コライダー、
ゾーン、重力、ライト、ワールド設定ヒントを読み取ります。

## 使い方

Python 3.12 で動作確認済みです。実行時は標準ライブラリだけを使います。
リポジトリのルートで、検証するファイルを指定してください。

```bash
python -m src.world_rules colony.colony.json
```

正常なら終了コード 0、不整合があれば 1 を返します。ファイルは変更しません。
標準出力には違反ごとにエラー種別、JSON パス、期待値、実測値を表示します。

```console
$ python -m src.world_rules tests/fixtures/invalid/invalid-08-budget-exceeded.json
budget-exceeded $.expected.triangles expected='<= 150000' actual=150001
```

メジャー 0 のうちマイナーが 2 より新しい場合は標準エラーに警告を出します。
警告だけなら終了コードは 0 です。トップレベルの未知フィールドは無視します。
生成パラメーターとエクスポート設定の内部を除き、既知オブジェクトの未知キーはエラーです。

## 検証範囲

通常モデルでは +Z 軸のリング形状、材質参照、性能予算、ゾーンと歩行床を検査します。
外半径 a = `bounds.max[0]` に対し、bounds の Z 両端は −0.4a ～ +0.55a を許容します。
`generation.parameters.structures` の有無や値を問わず、旧リングの ±0.073a も範囲内です。
外半径 400 m では −160 ～ +220 m となり、構造込みの実測 −138.4 ～ +200 m を受理します。
スポーンは2件以上で、各点は全体の bounds 内かつ高さ 0〜0.5 m にあり、回転は単位四元数です。
リスポーン高さは bounds の最小 Y から 10 m 引いて求めます。
`golden.fbx` は座標照合用で、マーカーを5点以上必要とします。

設定単体の静的検証には限界があります。実際の床や頭上の空間、アセットの実在、
FBX とハッシュの一致、Unity や SDK 上でのみ判明する不整合は検出できません。
仕様 §14 の未定事項には独自の制約を加えません。アバター設定は対象外です。

## 検証コマンド

セットアップ時に pytest をインストールします（確認環境は pytest 8.4.2）。
以降はネットワーク接続なしで実行できます。

```bash
python -m pytest -q
```

[検証基盤](src/validator_core.py) が JSON の読み込み、エラー収集、CLI を担当し、
[ワールド規則](src/world_rules.py) が仕様固有の制約を定義します。
テストは[異常系の一覧](tests/fixtures/invalid/manifest.md)から期待コードとパスを読み取ります。

## ライセンス

[MIT License](LICENSE)
