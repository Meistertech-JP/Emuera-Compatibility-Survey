# 範囲指定エラー直前の観測 / Before invalid range calls

展開した調査ZIPのルートから保存済み比較を検証できます。

    python -I -B evidence/range-boundary-readback/verify.py

各ケースの元の範囲指定を残し、呼出し前の表示、保留バッファ、結果欄、配列値を採取するERBを追加しています。再実行するときは、計測用ERBと該当ケースのERHを `ERB/` に、設定を実行フォルダー直下に置き、空の `CSV/` を用意します。使用エンジンのSHA-256は索引に記載されています。

Run the command above from the extracted archive root to verify the saved comparisons. The derived ERB reads display history, pending text, result slots and array elements before the original invalid-range operation. For a live replay, put the derived ERB and the case's ERH, if supplied, in `ERB/`, place the configuration in the run directory and create an empty `CSV/`. Engine hashes are in the index.
