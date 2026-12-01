# 数値関数エラー前の表示と結果欄 / Display state before numeric-method errors

各比較には計測用ERB、設定、3エンジンの保存出力、停止位置とSHA-256を収録しています。展開した調査ZIPのルートから、保存結果を検証できます。

    python -I -B evidence/math-prefault/verify.py

再実行する場合は、各ケースのERBを新しい作業ディレクトリの `ERB/` に置き、空の `CSV/` と同梱設定を用意します。本家ではエラー時に保存されるログを取得します。PyEmueraでは通常のCLIで同じ入力を実行します。エンジンの識別値は `index.json` に記載しています。

Each comparison includes a derived ERB, its configuration, saved observations from three engines, stop locations and SHA-256 hashes. Run the command above from the extracted archive root to verify the saved evidence.

For a live replay, place the case ERB under `ERB/` in a new working directory with an empty `CSV/` and the included configuration. Capture the error log produced by Native Emuera or run the same input through the standard PyEmuera CLI. Engine hashes are in `index.json`.
