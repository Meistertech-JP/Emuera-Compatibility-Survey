# EVENTDECL 境界10件の原ログ比較

[ケース別記録](index.json)

公開3.0.0、先行開発版806a53a8、本家の保存結果を同じERB・設定の範囲で照合しました。選択したBEFORE／AFTERの状態行は3者で一致します。本家2走と先行開発版のエクスポート済み履歴は原バイト一致です。公開3.0.0の履歴には差があり、先行開発版のstdoutに出た宣言警告と併せて確認できます。本家の自然終了は観測していません。

# Raw evidence for ten EVENTDECL boundary cases

[Case records](index.json)

The saved public 3.0.0 run, Native runs and earlier development run 806a53a8 have the same selected BEFORE/AFTER state lines. The exported histories of the two Native runs and 806a53a8 are byte-identical. The public 3.0.0 history differs. The case entries link the original and later streams, including the declaration warning in the earlier development run's stdout. Native natural exit was unobserved.

~~~sh
python -I -B evidence/eventdecl-raw-readback/check_eventdecl.py SURVEY.zip
~~~



## 保存条件でCLIを再実行する / Replaying the saved CLI inputs

WindowsとPython 3.12.10で、同梱のERB・設定をケースごとの新規ディレクトリに復元できます。公開3.0.0ではstdout・stderr、履歴、終了コードを保存原票と照合します。開発候補653eでは本家の保存履歴、選択した状態行と警告、CLIの終了コードを照合します。本家のGUIを起動する手順は[ハーネス](../../harness/README.ja.md)を参照してください。

On Windows with Python 3.12.10, restore each bundled ERB and configuration into a fresh directory. Public 3.0.0 checks both raw streams, the exported history and process exit. Candidate 653e checks the saved Native history, selected state lines, the warning and CLI exit. See the [harness](../../harness/README.md) for Native GUI runs.

~~~text
python -I -B evidence/eventdecl-raw-readback/replay_eventdecl.py SURVEY.zip PYEMUERA.pyz NEW-EVIDENCE.zip --survey-sha256 SURVEY_SHA256
~~~

単一ケースに絞る場合は `--case EVENTDECL_BOUNDARY_20261115_b-only-duplicate` を追加します。出力ZIPには比較結果、原出力、履歴が入ります。

Add `--case EVENTDECL_BOUNDARY_20261115_b-only-duplicate` to recheck a single case. The output ZIP includes the comparison, raw streams and exported history.

| Build | SHA-256 |
| --- | --- |
| 3.0.0 | `8a7b3697b97155c4dc994c8349c6756bb0401000d3bbccd8e85ff046e3774b35` |
| 3.1.0.dev1 candidate 653e | `653e83f0048b3732fb5012925dbc9a22132523ce77542a9da4c96af83b7a65d0` |