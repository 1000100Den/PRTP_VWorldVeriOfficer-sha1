# 異常系フィクスチャ manifest

異常例01〜18は標準例、19は構造込みの正常例04を基に、各例に違反を1つだけ入れた。コード・パス・期待値・実測値を検査する。
エラー報告には種別コード、JSONパス、期待値と実測値の対比が含まれること（format-spec.md §13）。

| ファイル | 検出されるべきエラー種別 | 違反箇所（JSONパス） | 違反内容 |
|---|---|---|---|
| invalid-01-missing-required.json | `missing-required` | `$.gravityMode` | 重力指定なし |
| invalid-02-type-mismatch.json | `type-mismatch` | `$.expected.triangles` | 整数の代わりに文字列 |
| invalid-03-unknown-key.json | `unknown-key` | `$.generation.scaleFactor` | 未知キー |
| invalid-04-value-out-of-range.json | `value-out-of-range` | `$.materials[0].color[0]` | RGB成分が1を超過 |
| invalid-05-duplicate-id.json | `duplicate-id` | `$.spawns[1].id` | スポーンID重複 |
| invalid-06-dangling-reference.json | `dangling-reference` | `$.modules[0].material` | 未登録の材質 |
| invalid-07-spawn-outside-walkable.json | `spawn-outside-walkable` | `$.spawns[0].position` | デッキ上限超過 |
| invalid-08-budget-exceeded.json | `budget-exceeded` | `$.expected.triangles` | 15万超過 |
| invalid-09-bounds-inverted.json | `bounds-inverted` | `$.bounds.min[0]` | X端点逆転 |
| invalid-10-invalid-enum.json | `invalid-enum` | `$.gravityMode` | 未対応の重力 |
| invalid-11-invalid-id-format.json | `invalid-id-format` | `$.spawns[1].id` | 小文字混在 |
| invalid-12-respawn-too-high.json | `respawn-too-high` | `$.bounds.min[1]` | 導出値が床面の5m下と等しい |
| invalid-13-collider-size-negative.json | `value-out-of-range` | `$.colliders[1].size[1]` | box寸法が負 |
| invalid-14-schema-version-major.json | `unsupported-version` | `$.schemaVersion` | メジャー違い |
| invalid-15-model-hash-format.json | `invalid-format` | `$.modelSha256` | SHA256桁数不足 |
| invalid-16-spawn-count.json | `spawn-count` | `$.spawns` | スポーン1件 |
| invalid-17-material-count-budget.json | `budget-exceeded` | `$.materials` | 材質13件 |
| invalid-18-root.json | `invalid-value` | `$.root` | 固定ルート名違反 |
| invalid-19-z-max.json | `value-out-of-range` | `$.bounds.max[2]` | 構造込みで外半径400 mのZ上限220 mを超過 |
