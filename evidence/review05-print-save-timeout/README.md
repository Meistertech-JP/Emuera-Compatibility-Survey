# Print boundaries, save slots and timed input

[Seven case records](batch-summary.json) compare the original Emuera log
lines and diagnostics with Windows and Alpine Linux. The character-list and
empty-print probes restore the archived CSV inputs. The two rejected
character-index conditions restore the source filename from the original
diagnostic. The historical fixture archive remains intact.

- The character-list cases check state around SKIPDISP and rejection of
  invalid character indices at the PRINT_ABL line.
- The empty-print cases compare single-space lines, evaluation markers and,
  where present, the division diagnostic. Both replays preserved the exact
  number of space-only lines in the tested output.
- SAVENOSBASE01 records 20 before the first input under both conditions.
  The second condition provides input only for the later wait.
- TINPUTDEFAULTSIDEFX01 uses the original ten-second expiry. The log matched
  Emuera byte for byte on both systems and the observed variables were 41
  and 42. To reproduce the observation, keep the first input pending until
  expiry, read the log and variables at the following input, then terminate
  the test. The PyEmuera replays used an active host timer. The pipe-backed
  generic CLI replay cannot supply this waiting condition.

## 出力、セーブ枠、時間制限入力

[7ケース](batch-summary.json)の本家ログと診断を、WindowsとAlpine Linuxで照合しました。
キャラ一覧と空の出力を扱うfixtureでは、保存済みCSVを同じ内容で復元しました。
登録キャラの添字を拒否する2条件では、本家診断に記録されたERB名も復元しました。
元の再生ZIPは保存しています。

- キャラ一覧では、SKIPDISP前後の状態と、無効な添字によるPRINT_ABLでの停止を照合しました。
- 空の出力では、半角スペースだけの行と評価順を示す行を比較しました。ゼロ除算のケースは
  診断位置と理由も一致しました。
- SAVENOSBASE01は2条件とも、最初の入力前に20を出力しました。2条件目の入力は
  その後の待機にだけ使われます。
- TINPUTDEFAULTSIDEFX01では、10秒の待機後に両OSのログが本家と原バイトで一致し、
  変数の値が41と42であることも確認しました。検証するには最初の入力をせずに期限まで待ち、
  次の入力待ちでログと変数を読み取ります。PyEmueraの再生ではタイマーが動作するホストを
  使いました。パイプ入力による汎用CLI再生では、この待機条件を再現できません。
