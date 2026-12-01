# P37 live-clock replay / P37 実時計での再観測

The replay inserts `OUTPUTLOG` before `QUIT` in the original [ERB](inputs/P37.original.ERB). Each engine's numeric and string timestamps are checked against its own launch interval. The [index](index.json) records the exact fields, time windows and engine hashes.

The [historical launch readback](historical-launch-readback.json) records the original launch conditions recovered after the replay. Both fixtures had no pre-staged configuration. Native Emuera wrote its configuration during initialization. The historical screen and output are separate from the instrumented replay.

元の[ERB](inputs/P37.original.ERB)の `QUIT` の直前に `OUTPUTLOG` を挿入しました。各エンジンが返した数値と文字列の時刻は、その実行の開始・終了時刻を基準に検査します。[索引](index.json)に実測値、時間幅、実行体のSHA-256を掲載しています。

[当初の起動条件の照合](historical-launch-readback.json)は、追試後に回復した元の起動条件を記録します。当初は両側とも個別設定を事前配置せず、本家では初期化中に設定ファイルが作成されました。元の画面と出力は、観測用の `OUTPUTLOG` を加えた追試と区別します。

Run on Windows from the repository root. Use the existing shared lock directory and a fresh output directory.

Windowsで、既存の共有ロックディレクトリと新規の出力先を指定し、リポジトリのルートから実行します。

```text
python -B evidence/p37-clock-replay-evidence-197/replay_p37_clock.py --native <Emuera.exe> --baseline <PyEmuera-3.0.0.pyz> --current <pinned-3.1.0-development.pyz> --lock-dir <shared-lock-dir> --out <new-output-dir>
```
