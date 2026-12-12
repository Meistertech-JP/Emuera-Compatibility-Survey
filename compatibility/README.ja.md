# 版別の観測履歴

[English](README.md) · [ケース履歴を開く](case-history.html)

[TWAITZERO01 の実測と本家の対照記録](../evidence/twaitzero01-350/README.ja.md)。時間0・フラグ1では通常のEnterで復帰しない。3.2.0正式版と3.5.0候補は4環境で一致した。

[本家との比較結果と観測範囲](../docs/ja/results.md) · [開発時の版間比較（PyEmuera 3.1.0と3.2.0）](../evidence/version-comparison-3.2.0/README.ja.md)

ケースID・判定・命令名で検索できます。ケース内では本家Emuera、公開版PyEmuera、開発候補の記録を識別し、実行条件、観測値、停止位置、比較範囲、根拠ファイルへ進めます。長い本文は原資料へのリンクで読めます。

`runs.jsonl` は同梱の比較資料から実行体を識別できた記録の索引です。各行にはケースID、収録元、エンジン、判明している実体のSHA-256、観測範囲、資料パス、JSON Pointerが入ります。保存実行、原観測、派生記録、VMでの再生を区別します。1回の実行に由来する複数の観測があるため、行数は独立した実行回数を表しません。版を識別できない資料もケースの証拠リンクから読めます。

`engines.json` は特定した実行体の正本です。新しい実行・観測・比較は `records.jsonl` に登録します。同じ条件を再実行するときは既存のケースIDを使い、条件や検証目的を変えたときは新しいケースを登録できます。

| レコード種別 | `kind`・`id` に加える項目 |
| --- | --- |
| `artifact` | `evidence/` 内の `path`、`bytes`、小文字の `sha256`、`role`、`condition_id`、`provenance` |
| `case` | 種別と名称の組を並べた `targets`、`requirement_ids`、`condition_id`、日英の `purpose`、`expected_channels`。後続ケースは任意の `related_case_id` または `related_case_ids` |
| `run` | `case_id`、`engine_sha256`、`condition_id`、証拠IDを並べた `fixture` と `evidence`、環境・終了状態・原票IDを記した `execution`。保存実行には `archive_row`、保存条件の再実行には `repeat_of` |
| `observation` | `run_id`、`channel`、`status`、実行の証拠IDと日英の `scope`。抽出方法は任意の `selector`、訂正理由は任意の `correction` |
| `comparison` | 2件の `observations`、`requirement_ids`、比較規則 `rule`（`exact`）、日英の `scope`。回帰抽出には `regression.expected_observation_id` を指定 |
| `scope_correction` | 元の `case_id`、`previous_sha256`、訂正後の説明 `scope` と理由 `reason`（日英） |

一つの条件の実行で複数の歴史ケースを観測した場合は、`related_case_ids` を使います。エンジンの実行ごとに `run` を1件登録し、観測ごとに原票の該当値を指定します。関連ケースはブラウザー、証拠照会CLI、SQLiteから検索できます。

日英のオブジェクトは `ja` と `en` の文字列を持ちます。標準出力、論理表示履歴、HTML読み戻し、保存ログ、結果変数、デバッガー、画素、入力待ちなどのチャンネルを区別します。値は指定チャンネルの原票から抽出し、既定はUTF-8の全文です。`selector` で文字コード `encoding`、1始まりの行番号 `line`、型付き値のJSON `pointer` を指定できます。空白と改行は保持します。任意の `value` と `verdict` は根拠と照合するためのアサーションです。`unobserved` と `unreachable` の値は null で、比較判定は `insufficient` になります。

保存実行では `archive_row` に runs.jsonl の `row_id` を指定し、`execution` を空オブジェクトにします。同じ条件の新規実行は `repeat_of` に同じIDを指定し、新しい実行情報を登録します。fixtureのパスとSHAが保存票に結び付くことを検証します。要件対応を確定していないケース単位の比較は `requirement_ids` を空にできます。回帰抽出には明示的な要件との対応が必要です。

旧ケースの説明を訂正する場合、`previous_sha256` は元の日英オブジェクトをキー順、区切り空白なし、UnicodeをエスケープしないJSONにしたUTF-8バイトのSHA-256です。訂正後の説明と理由を元証拠に結び付けます。

保存済みの実行索引と個別比較票は引き続き引用できます。旧形式からの再取込は専用の確認手順です。4,082件のIDと、後から更新された比較票に伴う既知の14件の差をSHA-256で照合します。

```console
python -B tools/import_legacy_version_observations.py
python -B tools/version_observations.py validate
python -B tools/build_case_history.py
python -B tools/build_case_history.py --check
```

通常の更新は[ケースの登録と再生成](../cases/README.ja.md)を参照してください。

保存済みのGUI追試は `gui-followups.json` から索引化します。PARCOV01では、Enter前後の画像と当時のERB・設定を既存の証拠索引から参照できます。観測範囲はEnter後の継続マーカーまでです。

LOADGLOBAL の切り詰めケースには、本家と公開3.0.0の保存観測、およびc038・固定候補f034による2形式のCLI再実行を収録しています。版別履歴でJSONと本家テキスト形式の入力・出力を確認できます。本家は継続マーカーまで観測され、自然終了は未観測です。
