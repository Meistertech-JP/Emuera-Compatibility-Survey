# Debug commands, level boundaries and SELECTCASE

Eight [case observations](batch-summary.json) use six archived Emuera input
conditions. Windows and Alpine Linux replayed the same fixtures. Each record
links to its Native log and stores the values compared on both systems.

- The three DEBUGOUTPUT218 entries share one execution condition. The replay
  matched the game log's evaluation counts and the debug messages emitted
  after the clear. The CLI debug stream retains previous messages and joins
  the first later message to the preceding text. The comparison starts at
  the `POST_RAW=` marker. Console clearing and debug line layout are outside
  this comparison.
- The DEBUGPRINTFORML argument is evaluated and the debug message appears when
  debug output is enabled. The disabled condition checks the counter and
  absence of the named message.
- The two level cases check the archived threshold inputs and result variables.
- PILOTSELECT15 checks the saved CASEELSE and no-match results before the
  input prompt. Replay ended at the prompt because there is no further input.

## デバッグ命令・レベル境界・SELECTCASE

[8ケースの比較記録](batch-summary.json)は、本家の保存済み6条件に対応します。
WindowsとAlpine Linuxで同じ入力を再生し、本家ログの参照先と両OSの比較値を記録しました。

- DEBUGOUTPUT218の3ケースは同一条件です。通常ログの評価回数と、消去後のデバッグ本文が一致しました。
  CLIのデバッグ出力には消去前の内容も残り、消去後の最初のメッセージが直前の行につながります。
  `POST_RAW=`から本文を比較し、デバッグ画面での消去と行配置は比較範囲から外しています。
- DEBUGPRINTFORMLはデバッグ有効時に引数を評価し、指定のメッセージを出力しました。
  無効時にはカウンターと該当メッセージが出ないことを確認しました。
- レベルの2ケースでは、保存済みの境界条件と結果変数を照合しました。
- PILOTSELECT15では、入力待ちの前に保存されたCASEELSEと非一致時の結果が一致しました。
  追加入力がないため、再生は待機箇所で終了しました。
