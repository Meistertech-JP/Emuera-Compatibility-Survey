# CALL and JUMP evaluation and stop positions

The six cases use the original inputs and the two saved Emuera runs for each
case. Both Native logs have the same bytes in each pair. The
[comparison report](batch-summary.json) links the results to their condition
keys and Native log hashes.

- The missing CALLFORM and CALLFORMF cases output the name helper marker
  before stopping. The CALL missing-destination case stops at the call.
  These three traces contain no argument helper marker.
- The callee division error occurs after argument evaluation and entry,
  inside the callee at line 32. The JUMP argument division error occurs
  at line 9 before the callee runs. The trace records the first argument.
- JUMPFORM with its default argument reaches the body, reports the resulting
  state and reaches the completion marker.

Windows and Alpine Linux replayed the same six inputs. The structured
case records compare the full selected trace and the observed error
location and reason. The CLI replay compares the listed evidence markers.
The original observations remain available by case and by line. The saved
stop evidence describes the observed execution before the error.

## CALL・JUMPの評価順と停止位置

6ケースについて、元の入力と本家の保存ログを使いました。各ケースの本家ログは
2回分とも原バイトが一致しました。[比較記録](batch-summary.json)から、条件IDと
本家ログのSHA-256をたどれます。

- 呼び出し先がないCALLFORM・CALLFORMFは関数名を求める補助関数を呼び出した後に停止します。
  CALLは呼び出し箇所で停止します。3ケースとも、引数評価を示す行は出力されません。
- CALLFORMで呼び出した関数がゼロ除算するケースでは、引数を評価して関数に入り、
  関数内の32行目で停止します。JUMPの引数でゼロ除算するケースは9行目で停止し、
  先に評価した引数の記録が残っています。
- JUMPFORMの既定引数のケースは本体に到達し、実行後の状態と完了行を出力します。

同じ6入力をWindowsとAlpine Linuxで再生しました。ケース別記録では対象の観測行すべてを
順に照合し、停止したケースでは診断位置と理由も確認しています。
