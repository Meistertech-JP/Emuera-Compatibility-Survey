# 元のERBでの待機解除 / Resumption on the original ERB

[再実行原票 / Replay receipt](original-fixture-replay.zip) · [当時の記録と観測器付き追試 / Historical record and instrumented follow-up](index.json)

本家Emuera1824+v24で `PRINTVKWC15` と `PRINTVDWC15` の元のERB・設定を使いました。隔離デスクトップの所有入力欄へ空Enterを1回送りました。前後の画面クロップと、エラー時に本家が保存した原ログを収録しています。

Enter前の画面には後続マーカーがありません。Enter後は `AFTER_EMPTY_*` と `FIRST_TERM_SIDE_EFFECT` が表示され、7行目のゼロ除算で停止します。`AFTER_FAULT_*` には到達していません。本家の原ログと現行f034の端末出力には半角スペース1個の行があり、公開3.0.0の端末出力では0文字でした。3.0.0とf034をEOFで起動した比較では、いずれも待機解除マーカーの前の4行目で停止しました。

元の2ケースの判定は `unverified` のままです。今回の結果は元と同じ入力での後続観測です。本家の自然終了は未観測です。

Both cases used the original ERB and configuration with Native Emuera1824+v24. One empty Enter was sent to the owned input control on an isolated desktop. The receipt contains the before/after window crops and the unaltered history that Native saved at the error.

No post-wait marker appeared before Enter. After Enter, the cases reached `AFTER_EMPTY_*` and `FIRST_TERM_SIDE_EFFECT`, then stopped at division by zero on line 7 without reaching `AFTER_FAULT_*`. Native's saved history and the f034 terminal stream contain a single-space line; the public 3.0.0 terminal stream contains an empty line. With EOF both PyEmuera builds stopped on line 4 before the post-wait marker.

The historical verdicts remain `unverified`. This receipt records later observations on the original inputs. Native was closed by the harness after capture, so natural exit remains unobserved.

Windowsで展開ルートから実行します。保存先は未作成のディレクトリを指定します。 / Run from the extracted root on Windows. Use a new output directory.

```text
python -I -B evidence/printwait-resumption-followup/replay_native_original.py . LOCK_DIRECTORY NEW_OUTPUT_DIRECTORY
```

CLIの原票はCP932で、各ケースの `cli-receipt.json` に固定版SHA-256、引数、入力バイト、終了コード、出力SHA-256を記録しています。 / The CLI receipts give the engine SHA-256, arguments, input bytes, exit status and hashes of the CP932 streams.
