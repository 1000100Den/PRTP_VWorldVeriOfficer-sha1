# colony.colony.json 仕様抜粋 v0.1

作成: 2026-12-10
対象: スペースコロニー生成物の受け渡しメタデータ `colony.colony.json`
正本: `workspace/research_notes/space-colony-blender-unity-boundary-spec-20261210-0244/report.md` §1・§3〜§5・§7
位置づけ: ChatGPT Plusトライアル課題04（ワールド設定バリデーター）の入力仕様。バリデーター実装者はこの文書とフィクスチャだけで実装できることを目標とする。

## 0. 前提と読み方

- 本ファイルは、1回の生成につき1パッケージで受け渡される `colony.fbx` のサイドカーである。意味データ（スポーン、コライダー、ゾーン、マテリアル、ライト、重力、生成来歴）の正本はこのJSONであり、モデル内の命名（`SPAWN_`／`COL_`／`MOD_` 等）は目視確認と照合用の鏡像である。
- 文字コードはUTF-8。座標はすべてUnityフレーム（Y-up、左手系、前方+Z、単位メートル）。四元数は使う場合 `[x,y,z,w]`（本v0.1の項目には現れない）。角度は度。色はリニアRGBA、各成分0〜1。
- 本抜粋に「未定」と書いた項目は、境界仕様v0.1時点で決まっていない。バリデーターは未定項目について、存在と型以上の判定をしないこと。
- 本抜粋で新たに固定した運用判断（トップレベル未知フィールドの扱い等）は、その旨を明記する。数値は正本レポートまたは本人決定事項（backlog課題1）にあるものだけを使う。

確定済みの前提（本人決定、2026-12-10）:

- 最初の対象類型はスタンフォードトーラス。外半径（構造全体の差し渡しの半径）400〜900m、チューブ半径は原案比率約0.073で比例（中心半径に対する比率。外半径 R に対してチューブ半径 r = R × 0.073 / 1.073、中心半径 = R − r）、単層甲板、内装中心、PC専用、収容1〜8人程度。
- 重力は平坦な床を歩行できる範囲でUnity下向き。放射状重力は将来検討。
- 照明はアンリット＋頂点カラーAO、シェーダーは標準アンリット系、環境音なし、ミラー・ポータルは今回は不要。
- 性能予算は15万トライアングル前後に据え置く。

## 1. トップレベル

必須フィールドは次の14件。1つでも欠落したらエラー（`missing-required`）。

| フィールド | 型 | 内容 |
|---|---|---|
| `schema` | string | 固定値 `"space-colony-boundary"`。異なる値はエラー（`invalid-value`） |
| `schemaVersion` | string | セマンティックバージョニング `MAJOR.MINOR.PATCH`（各非負整数）。形式不正はエラー。受け入れ側は同一メジャーのみ受理し、より新しいマイナーは警告とする（正本§5）。本v0.1ではメジャー `0` 以外はエラー（`unsupported-version`） |
| `generation` | object | 生成来歴（§2） |
| `frame` | object | 座標系宣言（§3） |
| `scaleReference` | object | スケール基準（§3） |
| `bounds` | object | 全体AABB（§3） |
| `expected` | object | 期待カウント（§3） |
| `modules` | array | モジュール一覧（§4） |
| `materials` | array | マテリアル表（§5） |
| `spawns` | array | スポーン一覧（§6） |
| `colliders` | array | コライダー定義（§7） |
| `zones` | array | ゾーン一覧（§8） |
| `lights` | array | ライト一覧（§9） |
| `worldHints` | object | ワールド設定ヒント（§10） |

未知フィールドの扱い（本抜粋での運用判断）:

- トップレベルの未知フィールドは無視する（前方互換。正本§5「unknown fields ignored by B」）。
- 既知オブジェクト内の未知キーはエラー（`unknown-key`）。タイプミス検出のためであり、トップレベルとは扱いが異なる。

## 2. generation（生成来歴）

全て必須。

| フィールド | 型 | 制約 |
|---|---|---|
| `id` | string | 非空。生成ごとに一意であること（単体ファイル内では形式のみ判定） |
| `generator` | string | 非空 |
| `generatorVersion` | string | 非空 |
| `blenderVersion` | string | 非空 |
| `seed` | integer | 整数（真偽値は不可） |
| `parameters` | object | 生成パラメータ。**キー構成は未定**。バリデーターはオブジェクトであることだけを判定し、中身は判定しない |
| `exporter` | object | `format` と `kwargs` を持つ（下記） |
| `exporter.format` | string | 固定値 `"fbx"`。異なる値はエラー |
| `exporter.kwargs` | object | Blender FBXエクスポーターの実引数。**キー構成は未定**（ゴールデンマーカー検証で設定ペアを確定し仕様v0.2へ反映する）。オブジェクトであることだけを判定する |
| `modelFile` | string | 非空。対応するモデルファイル名（例 `"colony.fbx"`） |
| `modelSha256` | string | 小文字16進数64文字。形式不正はエラー（`invalid-format`）。実ファイルとの一致判定はバリデーターの範囲外（受け入れ側の照合） |

## 3. frame / scaleReference / bounds / expected

`frame`（全て必須、固定値。異なる値はエラー `invalid-value`）:

| フィールド | 固定値 |
|---|---|
| `units` | `"metre"`（1単位 = 1m） |
| `up` | `"+Y"` |
| `forward` | `"+Z"` |
| `handedness` | `"left"` |
| `origin` | string（非空）。原点の定義文。例 `"colony centre axis at main deck floor"`。文言そのものは固定しない |

`scaleReference`（全て必須）:

| フィールド | 型 | 制約 |
|---|---|---|
| `humanHeightM` | number | `1.7`（人間基準。正本§3） |
| `doorHeightM` | number | 正の数（実例は2.1。固定値とはしない） |

`bounds`（必須）: `min` と `max`、各々数値3要素のベクトル。全軸で `min < max`。違反はエラー（`bounds-inverted`）。

`expected`（全て必須、非負整数）:

| フィールド | 予算（上限） |
|---|---|
| `triangleCount` | ≤ 150,000 |
| `rendererCount` | ≤ 64 |
| `materialSlots` | ≤ 16 |
| `colliderTriangles` | ≤ 20,000 |

予算超過はエラー（`budget-exceeded`）。予算値は正本§1・§3のプロトタイプ予算であり、本人決定で15万トライアングル前後に据え置き。

ベクトル共通規則: 数値3要素の配列。各要素は有限の数値（真偽値・文字列・NaN・無限大は型エラー）。

## 4. modules

配列。各要素はオブジェクトで、全フィールド必須。

| フィールド | 型 | 制約 |
|---|---|---|
| `id` | string | ID規則（§11） |
| `objectName` | string | `MOD_` / `INT_` / `EXT_` のいずれかで始まる（内装 `INT_`、外装 `EXT_`、その他モジュール `MOD_`。正本§3） |
| `zone` | string | `zones[].id` のいずれかを参照すること（参照先不在は `dangling-reference`） |
| `pivot` | vector3 | モジュールのローカル床中心または構造軸点 |
| `triangles` | integer | 非負整数 |
| `static` | boolean | v0.1では全ジオメトリ静的（正本§3）。`false` の扱いは**未定**（エラーにはしない） |

`modules[].triangles` の合計と `expected.triangleCount` の関係は**未定**（モジュール一覧が全体を網羅するか未確定のため、バリデーターは判定しない）。`rendererCount` とモジュール数の関係も同様に未定。

## 5. materials

配列。要素数 ≤ 8（予算。超過は `budget-exceeded`）。各要素は全フィールド必須。

| フィールド | 型 | 制約 |
|---|---|---|
| `name` | string | 非空。配列内で重複禁止（マテリアルは名前で同定される。未知の名前は受け入れ側で失敗とする） |
| `baseColor` | number[4] | 各成分0〜1 |
| `metallic` | number | 0〜1 |
| `roughness` | number | 0〜1 |
| `doubleSided` | boolean | 薄い間仕切り等のみ `true` を想定（正本§3）。値自体は判定しない |
| `textures` | array | 外部テクスチャ一覧。**要素の構造は未定**（色空間ロールの宣言方法を含む）。配列であることだけを判定する。テクスチャ埋め込みはしない |

値の範囲外はエラー（`value-out-of-range`）。

## 6. spawns

配列。要素数 ≥ 2（正本§4）。不足はエラー（`spawn-count`）。各要素は全フィールド必須。

| フィールド | 型 | 制約 |
|---|---|---|
| `id` | string | ID規則（§11） |
| `position` | vector3 | 床から約0.1m上を想定。相互制約は§12 |
| `yawDeg` | number | 度。範囲は固定しない |
| `emptyName` | string | `"SPAWN_" + id` と完全一致すること（鏡像命名の照合） |

## 7. colliders

配列。各要素に共通必須: `id`（ID規則）、`kind`（列挙 `mesh` / `box` / `capsule` / `sphere`。列挙外は `invalid-enum`）、`walkable`（boolean。歩行可能床は `true`）。

kind別の必須フィールド:

| kind | 必須フィールド | 制約 |
|---|---|---|
| `mesh` | `objectName`, `convex` | `objectName` は `"COL_" + id` と完全一致。`convex` はboolean。歩行可能な曲面甲板は簡略化した凹メッシュプロキシ（`convex: false`）を想定 |
| `box` | `center`, `size`, `rotationEulerDeg` | `center` / `rotationEulerDeg` はvector3。`size` はvector3で全成分が正。負・ゼロは `value-out-of-range` |
| `capsule` | `center`, `radius`, `height`, `axis` | `radius` / `height` は正の数。`axis` の**値の列挙は未定**（文字列であることだけを判定する） |
| `sphere` | `center`, `radius` | `radius` は正の数。中心・半径以外のフィールドは**未定** |

kindに不要なフィールドの扱いは**未定**（未知キーとして扱うかどうかを含む。v0.1では判定しない）。

コライダープロキシ1件あたりのトライアングル数上限（正本§4: 各 ≤2k）は、JSON側に件別カウント項目がないため静的判定不可。**未定**として残す。

## 8. zones

配列。各要素は `id`、`bounds`、`up`、`gravityMode` が必須。`audio`、`lights` は任意。

| フィールド | 型 | 制約 |
|---|---|---|
| `id` | string | ID規則（§11） |
| `bounds` | object | `min` / `max` 各vector3、全軸 `min < max` |
| `up` | vector3 | 単位ベクトル（長さ1。許容誤差は実装判断とし、フィクスチャでは厳密に1とする） |
| `gravityMode` | string | 列挙 `unity-down` / `radial-fiction`。列挙外は `invalid-enum`。本人決定により現行は `unity-down`（放射状は将来検討） |
| `audio` | object（任意） | `role`（string）を持つ。環境音は今回は無し（本人決定）のため、存在しても判定は型のみ。クリップ自体は受け入れ側資産 |
| `lights` | array（任意） | `lights[].id` への参照の配列。参照先不在は `dangling-reference` |

ゾーンが歩行可能コライダーIDを参照する形は正本§4に記述があるが、スキーマ実例に該当フィールドがないため、**フィールド名・要否は未定**。バリデーターは判定しない。

## 9. lights

配列。各要素は全フィールド必須。

| フィールド | 型 | 制約 |
|---|---|---|
| `id` | string | ID規則（§11） |
| `type` | string | 実例は `"point"`。**列挙の全体は未定**（文字列であることだけを判定する） |
| `position` | vector3 | |
| `color` | number[3] | 各成分0〜1 |
| `intensity` | number | 非負 |
| `rangeM` | number | 正の数 |
| `mode` | string | 列挙 `baked` / `realtime`。列挙外は `invalid-enum` |

注: 本人決定の照明方式はアンリット＋頂点カラーAOであり、ライトは意図宣言として残る。ライト数の上限は**未定**。

## 10. worldHints

全て必須。

| フィールド | 型 | 制約 |
|---|---|---|
| `respawnHeightY` | number | 相互制約は§12 |
| `spawnOrder` | string | 実例は `"sequential"`。**列挙の全体は未定**（文字列であることだけを判定する） |
| `mirrors` | array | 今回は不要（本人決定）のため空配列を想定。要素構造は**未定** |
| `portals` | array | 同上 |

収容人数（1〜8人程度、本人決定）を宣言するフィールドはスキーマv0.1に存在しない。**未定**。

## 11. ID規則と参照整合性

- ID（`modules[].id`、`spawns[].id`、`colliders[].id`、`zones[].id`、`lights[].id`）はケバブケース文字列: 正規表現 `^[a-z0-9]+(-[a-z0-9]+)*$`。違反は `invalid-id-format`。
- IDは各配列内で一意。重複は `duplicate-id`。
- `materials[].name` は配列内で一意。重複は `duplicate-id` として扱う。
- 参照は次の3種のみを判定する: `modules[].zone` → `zones[].id`、`zones[].lights[]` → `lights[].id`、鏡像命名（`spawns[].emptyName`、`colliders[kind=mesh].objectName`）とIDの一致。
- 参照先不在は `dangling-reference`。鏡像命名の不一致は `name-mismatch`。

## 12. 相互制約

1. **スポーンの歩行範囲**（`spawn-outside-walkable`）: 各スポーン位置は、いずれかのゾーンの `bounds` 内（全軸）にあること。これは静的近似であり、実際の歩行可能コライダーへのレイキャスト（真下0.5m以内に歩行可能面、頭上クリアランス等）は受け入れ側（Unity）の検証範囲で、本バリデーターでは判定しない。
2. **リスポーン高さ**（`respawn-too-high`）: `worldHints.respawnHeightY` は最下床より十分下であること。正本§7の受け入れ側基準「最下床 −5mより下」を静的判定に写し、本抜粋では `respawnHeightY ≤ bounds.min[1] − 5` とする（`bounds.min[1]` を最下点の代理とする運用判断）。
3. **予算**（`budget-exceeded`）: §3の `expected` 上限と、§5のマテリアル数上限。
4. **スポーン数**（`spawn-count`）: §6の2件以上。

## 13. エラー報告の要件

- 1件の違反につき1件のエラーを列挙する。複数違反がある場合は全て報告する（最初の1件で打ち切らない）。
- 各エラーには、エラー種別（本抜粋の括弧内コード）、JSONパス（例 `$.zones[0].gravityMode`）、期待値と実測値の対比を含める。
- 妥当な場合はエラー0件。CLIの終了コードは妥当時0、不整合時非0（ブリーフ04準拠）。

エラー種別一覧: `missing-required` / `type-mismatch` / `unknown-key` / `invalid-value` / `invalid-format` / `unsupported-version` / `value-out-of-range` / `bounds-inverted` / `invalid-enum` / `invalid-id-format` / `duplicate-id` / `dangling-reference` / `name-mismatch` / `spawn-count` / `spawn-outside-walkable` / `respawn-too-high` / `budget-exceeded`

## 14. 未定項目（v0.2以降で確定）

- `generation.parameters` のキー構成（類型・外半径・チューブ半径・甲板数等の宣言方法）
- `generation.exporter.kwargs` のキー構成（ゴールデンマーカー検証で設定ペア確定後）
- `materials[].textures` の要素構造と色空間ロールの宣言方法
- `colliders` の `capsule.axis` の列挙、`sphere` の追加フィールド、kindに不要なフィールドの扱い、プロキシ件別トライアングル数の宣言方法
- ゾーンから歩行可能コライダーへの参照フィールド
- `lights[].type` と `worldHints.spawnOrder` の列挙全体、ライト数上限
- `worldHints.mirrors` / `portals` の要素構造、収容人数の宣言フィールド
- `modules[].static` が `false` の場合の扱い、`expected` とモジュール合計・レンダラー数の関係
- 外観モード（観測デッキ＋メガストラクチャ景観）での原点・縮尺宣言（`scaleReference` での縮尺表現方法）
