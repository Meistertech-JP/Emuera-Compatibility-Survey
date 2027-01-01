# 開発者向け手順

[English](../en/developers.md) · [概要](../../README.ja.md) · [ケース記録](../../cases/README.ja.md)

## Survey 1.4.0 · PyEmuera 3.6.0

本家 Emuera 1.824+v24 の保存観測と照合した主シナリオは 2,898 件です。CPython・PyPy ともに Windows では全件、Alpine Linux では 2,896 件が所定範囲で一致しました。前版で Linux の環境差となった 10 件を実際の Tk で再確認し、Arial に関する 2 件が残りました。所定範囲の未確認は 0 件です。以前の観測を含む集計で、実測版で別途再確認した 31 条件は加算していません。

PyEmuera 固有の正式回帰は別集計です。4,461 件のうち Windows では 4,451 件合格・10 件対象外、Linux では 4,431 件合格・30 件対象外で、失敗とエラーはありません。公開版は実行コード、仕様、試験資産が実測版と同一のため、実測結果を引き継いでいます。

[版別履歴](../../compatibility/release-history.html) で本家との照合結果と製品試験を切り替えられます。[製品回帰の復元手順](../../harness/fixtures/regression/README.ja.md) · [PyEmuera 3.6.0](https://github.com/Meistertech-JP/PyEmuera/releases/tag/v3.6.0)

```console
python -B tools/case_database.py build --db ../survey.sqlite3
```

```sql
SELECT b.version, json_extract(b.payload, '$.review'), r.platform, r.outcome, count(*)
FROM release_regression r JOIN release_builds b USING (source_sha256)
GROUP BY 1, 2, 3, 4 ORDER BY 1, 2, 3, 4;

SELECT b.version, json_extract(b.payload, '$.review'), m.case_id, json_extract(m.payload, '$.effective.Lcp')
FROM release_main m JOIN release_builds b USING (source_sha256)
WHERE m.case_id = 'DISPLAYLINES202_C202_13' ORDER BY 1, 2;
```

コマンドは、配布ZIPを展開したフォルダーか、チェックアウトしたリポジトリのルートで実行します。Survey の検索と再生には Python 3.10 以上と標準ライブラリを使います。PyEmuera の正式回帰には Python 3.11 以上が必要です。生成するデータベースと回帰資産の保存先は、調査ディレクトリの外に指定してください。

ケース照会、SQLiteデータベースの生成、回帰資産の抽出は、Windows 10（Python 3.12.10）とAlpine Linux 3.24（Python 3.14.10）で確認しました。

構文・補助試験の正本もJSONLで管理します。入力、製品版ごとの結果、元証拠への参照を登録してからHTMLとSQLiteを生成します。全件を実行するコマンドは[再生リスト](../../harness/playlists/README.ja.md)にあります。

## 旧版（3.5.0・3.2.0）の記録

本家 Emuera 1.824+v24 の保存観測との比較では、CPython と PyPy のそれぞれで、主シナリオ2,898件のうち Windows は全件が所定の範囲で一致し、Linux は2,888件が一致、10件が環境固有差でした。公開前のビルド（pyz `353945e4…`）で主シナリオのうち表示・入力に関わる114件を再確認し、その他は実行経路が変わっていない既存の観測を引き継ぎました。Windows の長押し4件は、隔離した Tk 画面でキー状態を再現した結果です。

製品固有の正式回帰は CPython で実施し、別に集計しました。4,423件のうち、Windows は4,413件が合格、10件が対象外、Linux は4,393件が合格、30件が対象外で、失敗・エラーは両環境とも0件でした。

[版別登録記録](../../compatibility/release-history.html)・[正式回帰の証拠ZIP](../../evidence/version-comparison-3.5.0/2e3f3d6af714835d45b919089637f5d019e8588c9d2cae9bb58b03f6d81ae572/receipts.zip)

PyEmuera 3.2.0の正式回帰記録は、完全なpyz SHA-256をキーにした4,290 IDを対象とします。実測ビルド `72db890058df19c6b98e8571809231c1b1691dc6b86bbe04413088067ead0ea6` の結果はWindowsで4,279 PASS・11 SKIP、Linuxで4,263 PASS・27 SKIPで、両OSともFAIL・ERRORはありません。[実測ビルドの正式記録](../../evidence/version-comparison-3.2.0/review06-c28255cc-formal/summary.json)にSKIP理由があります。保存した端末出力の再比較と別経路の有限観測は[結果説明](results.md)と[追加観測の記録](../../evidence/native-v24/main-review06/README.ja.md)を参照してください。

## 公開版と測定原票の照会

Survey 1.4.0 のビュー `release_publications` で公開版と各実測対象を照合できます。原票との結合には `evidence_source_sha256` を使います。

```sql
SELECT survey_version, version, product_commit, pyz_sha256, source_sha256,
       measured_pyz_sha256, display_input_pyz_sha256, evidence_source_sha256
FROM release_publications WHERE version IN ('3.5.0', '3.6.0') ORDER BY version;
```

## 対象とケースを調べる

```console
python -B tools/query.py SET
python -B tools/query.py PRINTW01
python -B tools/query.py --case-evidence PRINTW01
python -B tools/query.py structural_syntax:PRINTDATA
```

`query.py` はUTF-8のJSONを標準出力へ書きます。Windows PowerShell 5.1でパイプから受けるときは、受信側もUTF-8にします。

```powershell
$previousEncoding = [Console]::OutputEncoding
try {
    [Console]::OutputEncoding = [System.Text.Encoding]::UTF8
    $json = (python -B tools/query.py expression_function:SUBSTRINGU) -join "`n"
    if ($LASTEXITCODE -ne 0) { throw "query.py failed ($LASTEXITCODE)" }
    $data = $json | ConvertFrom-Json
} finally {
    [Console]::OutputEncoding = $previousEncoding
}
```

確認した実行結果は次のとおりです。

| コマンド | 終了 | 結果 |
| --- | ---: | --- |
| `python -B tools/query.py SET` | 0 | 型付き対象 `command_or_syntax:SET` が1件。対象判定は `matched_in_finite_scope`。関連シナリオは `P30SIZEOOB` と `SETTRACE01_20261114` で、どちらも `matched_scoped`。`SET` はケースIDではないため `cases` は空です。 |
| `python -B tools/query.py --case-evidence PRINTW01` | 0 | 当初の判定は `matched_scoped`。ケースに結び付いた入力2件と出力4件を、リポジトリ相対パスとSHA-256付きで表示します。 |
| `python -B tools/query.py structural_syntax:PRINTDATA` | 0 | 型付き対象1件、関連シナリオ17件。`kind:NAME` の形で種別を指定した場合、別途 `--kind` は不要です。 |

`--kind` は型付き対象と一部の証拠欄を絞ります。ケースIDで一致した `cases` 欄からは除外しません。終了コード0は検索が完了したことを示します。指定した種別に一致したかどうかは、各欄の対象と件数で判断してください。`--partial` は、対象になる整合性エラーをスキップしたときに終了コードを変えます。終了コードと補助索引の読み方は[調査データの読み方](results.md)にあります。

保存済みのケース投影を1件表示するには[ケース表示](../../tools/CASE_READER.ja.md)を使います。レジスターのディレクトリと、その `manifest.json` 自体のSHA-256が必要です。SHA-256は、同じ配布物を測るのではなく、別の信頼できる経路で確認した値を指定します。終了コード0は検索と整合性確認が完了したという意味で、ケースの合格を意味しません。

## SQLiteを生成して検索する

データベースは派生データです。既定の保存先はOSの一時ディレクトリで、生成は一時ファイルを置き換えて完了します。

```console
python -B tools/case_database.py build --db ../survey.sqlite3
python -B tools/case_database.py stats --db ../survey.sqlite3
python -B tools/case_database.py query PRINTW01 --db ../survey.sqlite3
```

このツリーでの生成結果は次のとおりです。

```text
targets: 694 primary, 1 supplementary
requirements: 3359
cases: 3095 (114 grammar, 2898 main, 83 supplemental_mode)
case evidence rows: 282741
runs: 4082 (source: version_observations)
```

`stats` は同じ件数に加え、生成時刻を表示します。`query PRINTW01 --json` は、主シナリオの行、型付き対象、証拠入力2件、証拠出力4件、版別の実行2件を返します。このツリーの2件は、PyEmuera 3.0.0（`8a7b3697b97155c4dc994c8349c6756bb0401000d3bbccd8e85ff046e3774b35`）とPyEmuera 3.1.0.dev1（`5ab5fcca17232d57b74b7eb5ab227af9a0210aec483c084cf4119f7e9c53bc05`）です。他のプログラムから読むときは `--json` を付けます。元データを変更したあとは `build` をやり直します。

証拠行282,741件は、ケースからartifact IDへの参照です。ファイル282,741個ではありません。ファイルごとの公開パスとダイジェストはartifactテーブルにまとまっています。

## 回帰資産を取り出す

```console
python -B tools/export_regression.py export --registered-only
python -B tools/export_regression.py export --output ../survey-regression.zip
```

`--registered-only` は、[`compatibility/records.jsonl`](../../compatibility/records.jsonl) の比較のうち、`regression.expected_observation_id` がその比較自身の観測を1件指定しているものを取り出します。このツリーではrecordsファイルに登録がまだなく、コマンドは次を出力します。

```json
{"registered": [], "schema": "pyemuera-survey-regression.v1"}
```

`--registered-only` を付けない場合は、`cases/regression-baseline.zip` も読み込みます。製品側の歴史的な953ケースと、1,447件の取り込み参照を収めたベースラインです。書き出しは保存データを使用します。

[ケース案内](../../cases/README.ja.md)にある `verify-provenance` には、ベースライン受入時に固定したPyEmueraのソースZIPが必要です。1.1.0など後継の調査ZIPを渡すときは `--candidate` を付けます。信頼できるSHA-256とGitコミットを取得済みなら、`--survey-sha256` と `--survey-commit` で指定できます。公開調査ZIPだけから資産を取り出す場合は `export` を使います。

## 保存証拠を検査する

次のコマンドは配布物を読むだけで、内容は書き換えません。

```console
python -B tools/verify_saved_evidence.py
python -B tools/import_legacy_version_observations.py
python -B tools/version_observations.py validate
python -B tools/build_case_history.py --check
python -B tools/survey_browser/build_survey_browser.py --check
python -B tools/verify_public_c2.py
```

このツリーで確認した出力は次のとおりです。

| コマンド | 終了 | 出力 |
| --- | ---: | --- |
| `verify_saved_evidence.py` | 0 | 保存ケース観測1,780件。参照区分は `PUBLIC_INCLUDED` 1,750件、`PUBLIC_DERIVED` 726件。他の4区分は0件。fixture配置は172件。 |
| `import_legacy_version_observations.py` | 0 | `Verified preserved index: 4082 rows across 22 adapters.` |
| `version_observations.py validate` | 0 | `"rows": 4082` と、コレクションごとの件数を持つJSON。 |
| `build_case_history.py --check` | 0 | `case-history.html: matches (33,510,393 bytes)` |
| `build_survey_browser.py --check` | 0 | `survey-browser.html: 63,736,715 bytes` |

このコマンドは初回調査の 2,898 ケース、比較票 1,158 件と本家 v24 の到達限界 3 件を照合します。エンジンの実行はありません。公開されているケース ID、観測記録、適用範囲と期待値を検査します。内部の承認記録は含まれません。

`python -B tools/update_survey.py --check` は、生成HTMLと公開ファイル一覧をまとめて検査します。配布物を再生成するときに実行します。リリース対象外のファイルがあるGitチェックアウトでは、`--tracked` を付けるとGitの索引を一覧に使います。`--database` の保存先を調査ツリーの中にしてはいけません。

## PyEmuera 3.6.0 の第2候補（review-02）

製品のソースZIPのSHA-256で候補を識別します。正式回帰は既存4,449件に `test_tk_image_scheduling` の8件を加えた4,457件です。この候補では、両OSで正式回帰に使ったpyz、ソースZIP、製品コミットが配布用と一致します。公開記録には、読み込んだモジュールのパスのうち `PyEmuera.pyz` 以降とモジュールのSHA-256を残します。個人の環境を示す絶対パスは除きます。

主シナリオ2,898件の結果は第1候補の実測です。`main.jsonl` を当時のエンジン識別情報とともに保持し、`inheritance.json` で元の記録に結び付けています。第2候補ではLinux上のPyPyで、通信や描画に関係する31条件（実際のTk画面で29件、CLIで2件）を本家の記録と再照合しました。詳細は [追加観測の記録](../../evidence/version-comparison-3.6.0/a836aec2b087254f3fe266081b395310a11b2e3c87c52ee0d570393e27412ca6/receipts.zip) の `recheck.json` にあります。処理速度は互換性の判定に使いません。

`release_builds.source_sha256` と `release_regression(source_sha256, platform, test_id)` で既存の履歴と区別します。`python -B tools/release_history.py verify --check-html` で観測元、正式回帰、版別履歴のHTMLを照合できます。

## 観測を登録する

新しい実行、観測、比較は [`compatibility/records.jsonl`](../../compatibility/records.jsonl) に、1行1JSONで追加します。証拠ファイルは `evidence/` の下に置きます。項目の定義は [`compatibility/README.ja.md`](../../compatibility/README.ja.md) にあります。レコード種別は `artifact`、`case`、`run`、`observation`、`comparison`、`scope_correction` です。

1. 実行体のSHA-256が未登録なら、[`compatibility/engines.json`](../../compatibility/engines.json) に追加します。エンジン名は系列、SHA-256は個別のビルドを表します。
2. 証拠ファイルごとに `artifact` を登録します。`evidence/` からのパス、バイト数、小文字のSHA-256、役割、条件ID、出所を入れます。
3. 条件や検証目的が新しいときは `case` を登録します。既存の条件を再実行するときは、既存のケースIDを使います。
4. `run` を登録します。保存済みの実行は、[`compatibility/runs.jsonl`](../../compatibility/runs.jsonl) の `row_id` を `archive_row` に指定し、`execution` は空オブジェクトにします。その保存条件を新たに実行したときは、同じIDを `repeat_of` に指定し、新しい `execution` を記録します。fixtureのパスとダイジェストは保存票と一致させます。
5. チャンネルごとに `observation` を登録します。値は取り込みバイトから導出します。既定はUTF-8の全文です。selectorでは、文字コード、1始まりの行、JSON Pointerを指定できます。
6. `comparison` には観測IDを2つ、規則 `exact`、日英の範囲を指定します。`regression.expected_observation_id` は、その観測を回帰の期待値として書き出すときだけ設定します。
7. 説明文を訂正するときは `scope_correction` を登録します。`previous_sha256` は、訂正前の `{"en","ja"}` オブジェクトを、キー順、余分な空白なし、非ASCIIをエスケープしないUTF-8 JSONにしたバイト列のSHA-256です。

登録後に再生成して検査します。

```console
python -B tools/update_survey.py --database ../survey.sqlite3
python -B tools/update_survey.py --check
python -B tools/export_regression.py export --registered-only --output ../survey-regression.zip
```

[`tools/import_legacy_version_observations.py`](../../tools/import_legacy_version_observations.py) は、保全されている4,082行の索引を旧形式から読み戻す確認用です。歴史的な取り込み器と、その後の証拠索引との既知の差を検査します。新しく追加する観測は [`records.jsonl`](../../compatibility/records.jsonl) に記録します。

## 本家Emueraを基準に再生する

主シナリオ・構文・補助の再生は、既定で `cases/native-expectations/*.jsonl` の本家観測を参照します。ケースと条件ごとに、原票の行とSHA-256、または不足している観測を記録します。エンジンによる取得方法はアダプターで定義します。`native_compatibility` には本家比較の詳細を記録します。`platforms` の判定基準は集計の `platform_results_basis` を参照してください。[再生コマンドと比較規則](../../harness/playlists/README.ja.md)

## HTMLを再生成する

```console
python -B tools/build_case_history.py
python -B tools/survey_browser/build_survey_browser.py
python -B tools/update_survey.py --check
```

生成器は、リポジトリ内の記録から `compatibility/case-history.html` と `docs/survey-browser.html` を作り直します。`--check` は、生成結果と保存済みHTMLを比較します。`build_case_history.py --verify-hashes` は、版別の実行索引から参照している証拠のSHA-256とバイト数を照合します。

## PyEmuera 3.6.0 の第3候補（review-03）

[版別履歴](../../compatibility/release-history.html)で 3.6.0 公開版を選ぶと、第3候補で実測した正式回帰4,461件のOS別結果を確認できます。第2候補の4,457件は判定と対象外の理由を維持し、表示差分の送信を検査する4件を加えました。第3候補の pyz は両 OS で共通です。公開版は同梱文書と圧縮結果が異なります。

主シナリオ2,898件の判定は第1候補の記録を継承しています。第3候補で改めて本家の保存記録と照合した31条件（Linux PyPyのTk画面29件、CLI 2件）は、[証拠ZIP](../../evidence/version-comparison-3.6.0/c8dbcfa69133336b09c0f40d69a4c39a384fc8d90a46615e310d79df39fe1bcc/receipts.zip) 内の `recheck.json` で確認できます。回帰試験の追加分を主シナリオの件数には含めません。
