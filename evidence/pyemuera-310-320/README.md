# PyEmuera 3.1.0 / 3.2.0 — stdout

[版別履歴 / Case history](../../compatibility/case-history.html) · [主比較表 / Full main-case comparison](../version-comparison-3.2.0/cases.jsonl) · [実行原票集 / Execution receipts](../version-comparison-3.2.0/executions.zip)

公開済みの同一ケース・同一CLI条件に結び付いた実行について、両版の標準出力全文を比較しました。履歴には実行ごとの標準出力、終了コード、実行体の識別情報を収録しています。処理が終了コード1で止まった場合も、その時点までの出力を保持しています。

`pairs/<run_key>/condition.json` の `source_case` と `run_key` は、主比較表の `case_id` と `conditions[].run_key` に対応します。`pair.json` は両プロセスの独立した採取票です。起動を共有したケース、元の条件や観測箇所を確定できないケース、生成ファイル等の差は主比較表で確認できます。

The version history compares complete stdout from independently launched builds under recorded CLI conditions. It retains output through termination, including failures. Join `source_case` and `run_key` in each condition record to `case_id` and `conditions[].run_key` in the main table for the scope of the observation, shared launches and other process or file outcomes.
