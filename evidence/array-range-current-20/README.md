# 配列範囲20件の比較

固定ERBと本家の保存設定を使い、公開PyEmuera 3.0.0と開発版3.1.0.dev1を再実行しました。公開版では保存済みの標準出力・標準エラーを再現し、開発版では本家の保存OUTPUTLOGと原バイト一致し、後続処理も完了しました。本家は保存観測を使用しました。実行時刻、終了コード、入力とエンジンのSHA-256はケースごとに索引にあります。

# Twenty array-range comparisons

The fixed ERB and archived Native configuration were used to replay public PyEmuera 3.0.0 and development build 3.1.0.dev1. The public version reproduced the archived stdout and stderr. The development build matched the archived Native OUTPUTLOG byte for byte and reached the completion marker. Native observations are archived. The index records each run's times, exit code, input hashes and engine hash.

Verify the saved evidence / 保存証拠の再照合

    python -I -B evidence/array-range-current-20/check_stored.py SURVEY_ZIP
