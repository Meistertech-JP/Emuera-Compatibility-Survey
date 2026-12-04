# Saved state and output replay

The 15 linked main cases reused the original inputs, configurations and saved
Native Emuera logs. Each operating system ran 11 distinct conditions once
(Windows CPython 3.12.10 and Alpine Linux CPython 3.14.10).
The [batch report](batch-summary.json) records the engine and output hashes.
Each case report lists the source log, its SHA-256, the observed lines, and
the exact input hashes for each condition. All 11 complete UTF-16 output logs
match the corresponding Native logs byte for byte on each operating system.

- TOHALF and TOFULL cover three recorded inputs each.
- VARSIZE covers the default size of 1,000 and an explicit size of 200. Both
  conditions read back 42 at index 199. After writing the matching log, the
  compatibility replay exhausted its input at the subsequent INPUT command.
- CONST and GLOBAL cover integer and string declarations, with values read
  across function calls.
- RANDOMIZE, INITRAND and both forms of RAND share five fixed-seed runs. The
  selected observations include the random draws and helper call order. The
  complete log also captures both 625-entry RNG dumps.
- STRFORM and STRJOIN cover the string result, integer RESULT, and helper
  call order. LOADDATA covers the state and callback order after a save and
  load within the same engine. Cross-engine save interchange is a separate
  condition.

For example, from the Survey root, run:

```sh
python tools/replay_survey.py main --engine ./PyEmuera.pyz --case P30SIZECHANGE --output saved-state-replay
```

## 保存済みの状態と出力の再照合

主シナリオ15件を、元の入力・設定・本家Emueraの保存ログと照合しました。
Windows CPython 3.12.10とAlpine Linux CPython 3.14.10で、それぞれ11条件を1回ずつ実行しました。
[実行記録](batch-summary.json)にエンジンと出力のSHA-256を記載しています。
各ケースの記録から、条件ごとの本家ログ、そのSHA-256、観測した行番号、入力のSHA-256をたどれます。
両OSで11条件すべてのUTF-16出力ログが本家と原バイト一致しました。

- TOHALF・TOFULLでは、それぞれ3入力の変換結果を確認しました。
- VARSIZEでは既定の1,000とCSVで指定した200を確認し、どちらも添字199から42を読み戻しました。
  一致したログを出力した後、再生側は後続のINPUTで入力を使い切って停止しました。
- CONST・GLOBALでは、整数・文字列の宣言と、関数呼び出し間で共有される値を確認しました。
- RANDOMIZE・INITRANDと2種類のRANDは、固定シード5条件を共有します。
  乱数の値と補助関数の呼出順を照合でき、ログ全体には625要素の乱数状態が前後2回記録されています。
- STRFORM・STRJOINでは文字列結果、整数RESULT、補助関数の呼出順を確認しました。
  LOADDATAでは同一エンジンで保存・読み込みした後の状態とコールバック順を確認しました。
  エンジン間でのセーブの相互読み込みは別の検証条件です。
