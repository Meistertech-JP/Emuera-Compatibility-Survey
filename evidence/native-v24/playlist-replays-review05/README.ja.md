# 本家基準の再生結果

[English](README.md)

Emuera 1.824+v24の保存観測を、同一のPyEmuera 3.2.0実行物でWindowsとLinuxから照合しました。全ケースで条件キーと判定が両OSで一致しました。

| 再生リスト | 件数 | 観測範囲で一致 | 不一致 | 未確認 |
|---|---:|---:|---:|---:|
| 主シナリオ | 2,898 | 676 | 0 | 2,222 |
| 構文 | 114 | 114 | 0 | 0 |
| 補助試験 | 83実行モード | 83 | 0 | 0 |

主シナリオの前回のWindows再生から130件を追加で確認しました。PRINTKD系89件では共有の `OUTPUTLOG` 全行と状態値を照合しました。CSV数値系41件では元のERB・CSV・設定を照合し、保存済みの本家2走行から、選定出力、引数の評価順、停止位置、診断を確認しました。元の設定で一部の条件に到達しなかったCSV数値系4件は、到達した範囲の観測を追加し、ケース判定を未確認としました。[PRINTKDの原票](../../printkd212-replay/shared-run.json)・[CSV数値の原票](../../csvnum-original-results/index.json)

未確認2,222件は、主シナリオ全体についてこの再生器が本家観測と実行条件を照合したうえで、判定に必要な観測が不足した件数です。固定222件の補完調査では、実GUI、実時計、停止前の副作用などの個別手順と原票も使います。

- [主シナリオの記録とSHA-256](main.json)・[ケース別の両OS原票](main-replays-f40bb2d9.zip)
- [補助試験の記録とSHA-256](supplemental.json)・[モード別の両OS原票](supplemental-replays-f40bb2d9.zip)
- [構文の記録](../syntax-diagnostics-review05/README.ja.md)

```console
python -B tools/replay_survey.py main --engine /path/to/PyEmuera.pyz --output main-replay
python -B tools/replay_survey.py supplemental --engine /path/to/PyEmuera.pyz --output supplemental-replay
```
