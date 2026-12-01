# 設定照会の正常系 / CONFIGQUERY normal gate

[English](#english)

## 日本語

本家2走と公開PyEmuera 3.0.0の1走で、従来の公開版試行と同一のERB・設定を使用しました。ケースIDは `CONFIGQUERY_PUBLIC_NORMAL_GATE_20261116`、今回の追試IDは `CONFIGQUERY_PUBLIC_NORMAL_GATE_NATIVE_FIXED_20261130` です。結果変数、ヘルパーの評価回数と順序、戻り値を含む18マーカーを確認しました。3走の保存履歴は原バイトで一致したため、履歴は1本、実行票は個別に収録しています。本家の自然終了は未観測です。

Windowsで展開先のルートから下のコマンドを実行します。PyEmueraのpyzと共有ロック用ディレクトリーには実際のパスを指定します。出力先には存在しないディレクトリーを指定してください。本家は隔離デスクトップで起動し、キーボード入力なしで観測します。

## English

Two Native Emuera runs and one public PyEmuera 3.0.0 run used the ERB and configuration from the original public run. The historical case is `CONFIGQUERY_PUBLIC_NORMAL_GATE_20261116`. The new replay ID is `CONFIGQUERY_PUBLIC_NORMAL_GATE_NATIVE_FIXED_20261130`. The 18 markers cover result variables, helper evaluation count and order, and return values. The three history files were byte-identical. One copy of the history and separate run receipts are provided. Natural exits were unobserved for the Native runs.

Run the command below on Windows from the extracted survey root. Supply the path to the public pyz, an existing shared-lock directory and a new output directory. The Native harness uses an isolated desktop and sends no keystrokes.

```powershell
python -B evidence/configquery-normal-gate-replay/replay.py --survey . --native-zip "vendor/emuera/Emuera1824-v24-with-notices.zip" --public-pyz "PyEmuera-3.0.0.pyz" --lock-dir "." --out "configquery-normal-gate-readback"
```
