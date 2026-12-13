# colony.colony.json 境界仕様 v0.2

UTF-8 JSON。Unity 左手系、Y 上、前方 +Z、単位 m。トーラス軸は +Z、
リングは XY 平面。最下部デッキ中心が原点、中心半径 R のトーラス中心が (0, R, 0)。
[Blender 生成側](https://github.com/1000100Den/SPCHabitatsGen4VRC_Blender-sha1/tree/8282f062d22b1e96b5b832bb3151a07e4f884006)
の schema/colony.schema.json、src/colony_core/{sidecar,model}.py に基づく静的検査。

## 1. ルート

以下と§2〜§10の各項目は必須。トップレベルの未知キーは無視し、
既知の子オブジェクトでは§2の自由記述部分を除き未知キーを拒否する。
旧 frame、scaleReference、lights、worldHints は参照しない。

- schema は `space-colony-boundary`、root は `COLONY_ROOT`、gravityMode は `unity-down`。
- schemaVersion は先頭ゼロのない非負整数3つをドットで結ぶ。0.2.0 を受理し、
  メジャーが0以外なら失敗、0のマイナーが2超なら警告する。旧版の構造変換は行わない。
- modelFile は `colony.fbx` または `golden.fbx`。modelSha256 は小文字16進64桁。

## 2. generation

generator、version、blenderVersion は空でない文字列、seed は整数。
parameters、exporter はオブジェクト。内部の設定は生成側に委ねる。

## 3. bounds と expected

bounds.min と max は有限数3成分の配列（以下ベクトル）。全軸で min < max。
expected は下表の非負整数を持つ。

| objects | triangles | renderers | slots | materials | colliderTriangles | largestProxy |
|---|---|---|---|---|---|---|
| 上限未定 | ≤150000 | ≤64 | ≤16 | ≤8 | ≤20000 | ≤2000 |

## 4. modules

各要素は id（MOD、INT、EXT）、position（ベクトル）、material（materials の id）、
triangles（非負整数）を持つ。以下、括弧内の英大文字は§11の接頭辞。

## 5. materials

最大8件。id（MAT）、color（RGB 各0〜1）、shader（unlit）、vertexColor（AO）、
doubleSided（false）。

## 6. spawns

id（SPAWN）、position（ベクトル）、rotation（単位四元数）。
四元数は有限数4成分 [x,y,z,w] で、丸めを考慮しノルムと1の差を 1e-6 まで許容する。

## 7. colliders

id（COL）と type を持つ。box は center、正の size（各ベクトル）、rotation（§6）。
mesh は position（ベクトル）、walkable（真偽値）、triangles（整数0〜2000）。

## 8. zones と markers

それぞれ id（ZONE または MARK）と position（ベクトル）を持つ。

## 9. textures

.png で終わるパス文字列の配列。空配列を許可する。

## 10. ゴールデン

modelFile が golden.fbx の場合は非リングの座標照合用モデル。markers は5点以上。
spawns、zones、colliders は空配列でよい。§12のリング・歩行・復帰条件は適用しない。
配列の型、各要素、全体 AABB の順序や予算は検証する。

## 11. ID と参照

§4〜§8は配列。id は接頭辞、アンダースコア、英大文字・数字・アンダースコア1文字以上の順。
全配列で一意とし、modules の材質参照を解決する。旧鏡像名は使用しない。

## 12. 通常モデルの相互制約

- bounds は X 原点対称、外半径 a = max.x は400〜900 m、min.y < 0。
  太陽電池パネルと反射板を含められるよう、Z 両端は structures の有無や値にかかわらず −0.4a 以上 +0.55a 以下
  （丸め許容 1e-6 m）。FBX の全頂点は検査しない。
- ゾーン1件以上、walkable が true の mesh 1件以上、スポーン2件以上。
  各スポーンは bounds 内かつ 0 ≤ y ≤ 0.5。境界を含む。
- 復帰高さは min.y − 10 m。最低床面 y = 0 より厳密に5 m超下（< −5 m）。
  導出値が高すぎる場合は min.y の違反を respawn-too-high として報告する。
  境界逆転や下端異常に由来する二次的なスポーンエラーは省く。

## 13. 報告

違反ごとにコード、JSON パス、expected、actual を1行に出力する。
[異常系一覧](../tests/fixtures/invalid/manifest.md)のコードに加え、
zone-count、missing-walkable、marker-count は各件数不足を示す。
回転の非単位、X 非対称、Y 下端異常は invalid-value、Z 超過は value-out-of-range。

## 14. 未決事項と出典

生成オプションの内部整合や FBX 実測値と expected の一致は判定しない。
既存の正常例3件と golden.colony.json は
[Unity 側の受入例](https://github.com/1000100Den/SPCHabitatsGen4VRC_Unity-sha1/tree/24eda5c882110535139776da23f135e0d38ca775/tests/fixtures/valid)
から取得した（MIT、Copyright (c) 2026 Paratap）。異常例01〜18は標準例から反復する壁を省いて作成した。
構造込みの正常例04は外半径400 mの例から反復する壁とブロックのコライダーを省き、
structures を true にして実測の bounds を適用した。異常例19はその max.z だけを 221 m に変更した。
