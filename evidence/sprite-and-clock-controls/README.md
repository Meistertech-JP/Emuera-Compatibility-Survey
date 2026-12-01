# 共通の資源条件でのスプライト照会と固定設定による時計比較

- スプライト照会の式形・命令形は、本家の保存原票が特定するERB、設定、BMP、CSVで本家と現行候補を実行しました。両ケースとも新しい本家ログは保存ログと原バイトで一致し、現行候補は選択した値・状態・完了マーカーが一致しました。公開3.0.0は資源あり・なしの両方で対象実行前に停止しました。
- P37は元のERBにOUTPUTLOGを1行追加し、固定設定で3エンジンを実行しました。数値と文字列で返した時刻は、エンジンごとの計測窓に収まりました。過去のP37で使用された設定は未確定です。

# Sprite queries with common resources and clock comparison with fixed configuration

- The sprite expression and command used the ERB, configuration, BMP and CSV pinned by archived Native receipts. Both new Native logs reproduced the archives. The current build matched the selected values, state and completion markers. Public 3.0.0 stopped before executing the target with either resource set.
- P37 used one additional OUTPUTLOG line and a fixed configuration. Each of the three engines returned numeric and string clock values within its own measured window. The configuration used by the original P37 run remains unconfirmed.

候補を展開したルートで保存証拠を再照合できます。 From the extracted survey root:

```text
python -I -B evidence/sprite-and-clock-controls/check_stored.py SURVEY_ZIP
```
