# 失敗する処理で到達した評価の観測 / Observations at failing evaluation boundaries

展開した調査ZIPのルートから保存証拠を再照合できます。

    python -I -B evidence/helper-stop-readback/verify.py

各ケースには計測用ERB、元の補助ファイル、設定、3エンジンの出力があります。計測用ERBとERHを `ERB/` に、CSVを `csv/` に、設定を実行フォルダー直下に置いてください。CSVがない場合は空の `CSV/` を用意します。元の停止と観測範囲は比較票で確認できます。

The case directory supplies the instrumented fixture, supplementary inputs, configuration and three-engine output. Preserve the relative ERB, CSV and configuration paths for a live replay. The comparison record states the reached observation and the original error boundary.
