# PRINT A の原入力による照合 / PRINT A original-input verification

4ケースで使われたCSV 10点を、PyEmueraの `examples/smoke/CSV` から回収しました。各ファイルのSHA-256は当時の起動記録と一致します。ERB、設定、保存済み本家ログ、公開3.0.0の標準出力・標準エラーの所在とハッシュは [照合記録](f034-original-inputs.json) にあります。

検証器は保存ログの半角スペース1文字だけの行を照合します。`--public` と `--candidate` を指定すると、固定SHA-256のPyEmueraを一時フォルダーで起動し、終了コードと出力のバイトを比較します。実測環境はWindowsのCPython 3.12.10、日本語コードページ932です。本家側は保存ログの照合です。エラー後の命令や未実行の待機付き変種は、この4ケースの比較範囲外です。

The original ten CSV files came from PyEmuera's `examples/smoke/CSV`. Every SHA-256 matches the historical launch record. The [verification record](f034-original-inputs.json) identifies the ERB, configuration, archived Native logs and released 3.0.0 streams.

The verifier checks one-ASCII-space rows in the archived Native logs. With `--public` and `--candidate`, it replays the inputs with the pinned PyEmuera executables in temporary directories and compares exit codes and output bytes. The reference environment was Windows, CPython 3.12.10 and code page 932. Native comparison uses archived logs. Commands following a stop and unexecuted wait variants are outside the four cases' observation scope.

```powershell
python -I -B evidence/print-mode-outputlog-20261124/verify_original_inputs.py
python -I -B evidence/print-mode-outputlog-20261124/verify_original_inputs.py --public PyEmuera-3.0.0.pyz --candidate PyEmuera-3.1.0.dev1.pyz
```

CSV: Copyright (c) 2026 Meistertech-JP, [MIT](../../LICENSE).
