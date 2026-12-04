# ケースを調べる

[English](README.md)

[版別の観測履歴](../compatibility/case-history.html)ではケースIDから結果を読めます。[命令リファレンス](../docs/survey-browser.html)では命令名から要件・用例・原ログをたどれます。どちらもオフラインで閲覧できます。

| ファイル | 1行の単位と用途 |
| --- | --- |
| [syntax.jsonl](syntax.jsonl) | 別枠の構文ケース1件。入力、版別の観測、根拠をたどる |
| [supplemental-items.jsonl](supplemental-items.jsonl) | 補助調査1項目。実行を伴わない調査も含む |
| [supplemental-modes.jsonl](supplemental-modes.jsonl) | 補助試験の実行モード1件。所属項目、入力、版別の観測をたどる |
| cases.jsonl | 主シナリオ1件。case_id、当時の判定、型付き対象、入力・出力資料と比較票への参照を保持する |
| requirements.jsonl | 要件IDと型付き対象の組。caseLinks は記録された別名からケースIDへの対応。要件の原文・訳文・役割は reference/requirements_ja.jsonl を使う |
| targets.jsonl | 主対象1件。種別と名前で識別し、当時の対象判定、関連ケースと証拠を保持する。分類・仕様本文は reference/ 内の既存原稿を使う |
| artifacts.jsonl | 資料1件。安定したIDから、公開パス・SHA-256・役割・割り当て根拠を引ける。同じ内容を複数条件で使った場合も条件との対応を保持する |
| reader-layout.json・reader-projections.jsonl | 旧形式226対象、個別の観測抜粋、翻訳、補助調査などを既存HTMLに戻すための表示データ |

入力資料の byte_match_only はバイト一致、shared_inputs は共有入力、case_linked_evidence はケースとの対応が記録された資料です。未知の出力、未到達、証拠のない比較は各ケースの元の範囲を引き継ぎます。主対象694件の外にある _Rename.csv の構文前処理1件も、主シナリオに記録された参照を保持しています。

編集時は既存のケースIDと資料IDを維持します。新しい版で同じケースを実行した場合は版別の実行・観測を追記します。独立した実行か不明な履歴を件数に換算しないでください。行形式は [JSON Schema](record.schema.json) にあります。証拠の公開範囲と原判定を来歴に従って保持します。

リポジトリ直下で次を実行すると、ケース正本と既存の仕様・翻訳原稿から統合リファレンスを再生成し、配布HTMLとの一致を検査できます。

```console
python -B tools/survey_browser/build_survey_browser.py --check
```

旧資料からの移行を確認する場合は、空の出力先を指定して次を実行します。元のケースID・判定・型付き対象を確認できます。オフライン資料の生成には、後から追加した証拠や要件の編集を含む現行のJSONLを使います。

```console
python -B tools/survey_browser/import_review_433e.py ../reimport-check
```

比較票のフィールド参照 `{"$field":"preview"}` は、同じ行の record_path・record_pointer が示す原票の欄を使用します。資料の `{"decode":"cp932"}` 等は、SHA-256を照合した原バイトを指定の文字コードで読みます。

`python -X utf8 -B tools/query.py --case-evidence CASE_ID` でも、元の比較で参照した資料とケース正本に追記した証拠を確認できます。観測ファイル、比較票、再実行手順の参照先は配布manifestと照合します。

## 新しい観測の登録と再生成

新しい実行体は [版一覧](../compatibility/engines.json) にSHA-256を登録します。固定入力・証拠は `evidence/` に置き、ケース・実行・観測・比較との対応を [records.jsonl](../compatibility/records.jsonl) に記録します。項目と制約は[版別観測の登録仕様](../compatibility/README.ja.md)を参照してください。

```console
python -B tools/update_survey.py --database ../survey.sqlite3
python -B tools/update_survey.py --check
python -B tools/export_regression.py export --output ../survey-regression.zip
```

他のファイルがあるGit作業ツリーでは、新規原稿と証拠をステージし、最初の2コマンドに `--tracked` を付けます。配布ZIPの展開先ではそのまま実行できます。SQLiteと回帰抽出ZIPは作業ツリーの外に生成します。

## SQLiteで調べる

リポジトリ直下で次を実行します。DBの保存先はリポジトリの外に指定します。

```console
python -B tools/case_database.py build --db ../survey.sqlite3
python -B tools/case_database.py query GLOBAL03 --db ../survey.sqlite3
python -B tools/case_database.py stats --db ../survey.sqlite3
```

query に `--json` を追加すると、同じ関係をツールから取得できます。データを更新したときは build で再生成します。

[命令解説・翻訳原稿の編集手順](../reference/README.ja.md)
