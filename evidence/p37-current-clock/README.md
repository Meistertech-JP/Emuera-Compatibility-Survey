# GETTIME実時計の再観測 / GETTIME live-clock replay

[観測索引 / Observation index](index.json)

P37の過去の画面とCLI出力に、固定入力での本家・公開3.0.0・現行3.1.0.dev1の再実行を追補しています。各起動の開始・終了時刻を記録し、17桁の時刻と秒単位の文字列がそのエンジン自身の起動範囲に入ることを確認しました。二つの時刻欄と残りのRESULT・RESULTS欄を、生ログから照合できます。

The three replays supplement the archived Native screen and public CLI output for P37. Each numeric timestamp and formatted string is checked against its own process window. The stored logs also show the unaffected RESULT and RESULTS cells.

後日の[当初の起動条件の照合](../p37-clock-replay-evidence-197/historical-launch-readback.json)で、元の両実行は個別設定を事前配置せず、本家が起動時に設定を書き出したことを確認しました。その設定と元のERBは、追試の固定入力を作る基準になりました。追試はQUITの直前にOUTPUTLOGを加えています。時刻値は実行ごとに、その起動の時間幅で照合します。

The later [historical launch readback](../p37-clock-replay-evidence-197/historical-launch-readback.json) confirms that neither original run had a pre-staged configuration and that Native wrote its configuration during startup. That configuration and the original ERB formed the basis of the fixed replay inputs. The replay adds OUTPUTLOG before QUIT and checks each time value within its own process window.

```text
python -I -B evidence/p37-current-clock/check_stored.py SURVEY_ZIP
```
