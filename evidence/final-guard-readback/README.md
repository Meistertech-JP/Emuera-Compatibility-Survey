# 算術と集計の停止直前 / Before decrement and aggregate errors

展開した調査ZIPから保存証拠を再照合できます。

    python -I -B evidence/final-guard-readback/verify.py

各ケースの計測ERBは元のエラーを残し、直前の表示履歴・保留バッファ・変数を採取します。再実行ではERB・ERHの相対位置と設定を維持してください。各エンジンのSHA-256は索引にあります。

Each instrumented ERB preserves the original error and captures the display history, pending text and selected variables before that operation. Keep the original file layout and configuration for a live replay. The index pins each engine by SHA-256.
