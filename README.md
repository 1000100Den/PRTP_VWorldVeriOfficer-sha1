# PRTP_VWorldVeriOfficer

ワールド設定フォーマットのバリデーター（ワールド側のみ）。対象はスペースコロニー生成物の受け渡しメタデータ `colony.colony.json`（境界仕様v0.1のサイドカーJSON）で、設定ファイルの不整合をUnityエディタを開く前に検出できるようにする。アバター側は今回対象外。

対象フォーマットの仕様は [docs/format-spec.md](docs/format-spec.md) が正本。静的検証で検出できる範囲には限界があり、エディタ上でのみ判明する不整合（参照先アセットの実在、SDK側の制約等）は本ツールでは検出できない。

## 状態

ChatGPT Plus無料トライアルのCodex課題として実施中。詳細は [docs/brief.md](docs/brief.md) を参照。

## 検証コマンド

```bash
python -m pytest -q
```

## ライセンス

MIT License（[LICENSE](LICENSE) 参照）
