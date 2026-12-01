# PRINTVKW / PRINTVDW の待機解除と停止

`PRINTVKWC15` と `PRINTVDWC15` の追補です。原試行の判定は未検証です。追補のERBには待機前と待機解除後の `OUTPUTLOG` が追加されています。本家の隔離実行は各2回で、入力前とEnter後の保存ログに同じマーカーが記録されています。

PyEmuera 3.0.0と3.1.0.dev1では、空の標準入力を閉じると5行目で `E_INPUT_EOF` になり、待機後のマーカーは出ません。Enterを1回送ると、両版で本家と同じ順序で処理を継続し、第1項の副作用を記録した後、9行目で停止します。本家の自然終了は観測範囲外です。

保存ログは、ZIPから `check_stored.py` を取り出して `python check_stored.py survey.zip` で照合できます。固定版のCLIを再実行する場合は、Windowsで `--public PUBLIC.pyz --candidate CANDIDATE.pyz` を加えます。エンジンのSHA-256は `index.json` にあります。

# PRINTVKW / PRINTVDW resumption and stop

This supplement covers `PRINTVKWC15` and `PRINTVDWC15`. The original verdict remains unverified. The instrumented ERB adds `OUTPUTLOG` checkpoints before and after the wait. Each case ran twice in isolated Emuera sessions and recorded the same markers before input and after Enter.

With stdin closed and empty, PyEmuera 3.0.0 and 3.1.0.dev1 report `E_INPUT_EOF` at line 5 without reaching the post-wait markers. One Enter resumes execution in the same order as Emuera, records the first operand's side effect, and stops at line 9. Natural exit of Emuera was outside the observed scope.

Extract `check_stored.py` from the ZIP and run `python check_stored.py survey.zip` to check the archived evidence. On Windows, add `--public PUBLIC.pyz --candidate CANDIDATE.pyz` to repeat the CLI runs. The engine SHA-256 values are in `index.json`.

