# 本家基準の再生結果

[English](README.md)

Emuera 1.824+v24の保存観測を、同一のPyEmuera 3.2.0実行物でWindowsとLinuxから照合しました。全ケースで条件キーと判定が両OSで一致しました。

| 再生リスト | 件数 | 観測範囲で一致 | 不一致 | 未確認 |
|---|---:|---:|---:|---:|
| 主シナリオ | 2,898 | 870 | 0 | 2,028 |
| 構文 | 114 | 114 | 0 | 0 |
| 補助試験 | 83実行モード | 83 | 0 | 0 |

最初の全件再生で676件が一致しました。PRINTKD系89件では共有の `OUTPUTLOG` 全行と状態値を照合しました。CSV数値系41件では元のERB・CSV・設定を照合し、保存済みの本家2走行から、選定出力、引数の評価順、停止位置、診断を確認しました。元の設定で一部の条件に到達しなかったCSV数値系4件は、到達した範囲の観測を追加し、ケース判定を未確認としました。[PRINTKDの原票](../../printkd212-replay/shared-run.json)・[CSV数値の原票](../../csvnum-original-results/index.json)

同じ実行物で、保存済みの本家原票を新たに結び付けた154件を再生しました。対象はFIND系64件、MATCHARRAY系36件、MONEY系24件、CSVTEMPLATEINVOKE系30件です。全件再生と同じ条件キーを確認し、154件の判定を追加しました。[両OSの追試原票](main-followup-f40bb2d9-154.zip)

候補 `5422d81f` では、複合代入24件を追加しました。正常終了の20件では `OUTPUTLOG` 全体を、ゼロ除数で停止する4件では停止前の出力、停止位置、診断本文を照合しました。[複合代入の原票](../../compound-248-original-historical/index.json)・[ゼロ除数の原票](../../compound-248-zero-original-historical/index.json)

さらに、同じERB・設定ファイルに結び付くUCUNIT系16件を両OSで照合しました。到達して出力された状態マーカーを比較しています。[本家原票](../../ucunit-gate-charatu-original-historical/index.json)・[両OSの追試原票](main-ucunit-replays-5422d81f.zip)

主シナリオの未確認2,028件では、実行条件に対応する本家観測が判定に足りません。未確認があるため、主シナリオ再生の終了コードは両OSで1です。固定222件の補完調査では、実GUI、実時計、停止前の副作用などの個別手順と原票も使います。

- [主シナリオの記録とSHA-256](main.json)・[ケース別の両OS原票](main-replays-5422d81f.zip)
- [補助試験の記録とSHA-256](supplemental.json)・[モード別の両OS原票](supplemental-replays-5422d81f.zip)
- [構文の記録](../syntax-diagnostics-review05/README.ja.md)

```console
python -B tools/replay_survey.py main --engine /path/to/PyEmuera.pyz --output main-replay
python -B tools/replay_survey.py supplemental --engine /path/to/PyEmuera.pyz --output supplemental-replay
```
