# INPUTMOUSEKEY の期限なし待機

引数が0と負数の2ケースです。本家Emueraの各2回の隔離実行では、約703msの入力なし区間に後続出力が現れず、表示領域へのクリック後に `OBS239` と `DONE239` を記録しました。引数は一度評価され、`RESULT:0..4` にはイベント値が入り、`RESULT:5` と `RESULTS` は初期値を維持しました。完了マーカーの採取後に本家プロセスを終了しました。

同じERB・設定を使うWindowsのリダイレクト実行では、公開3.0.0は読み込み時に `E_LOAD`、開発版は命令へ到達して `E_UNSUPPORTED` を返しました。いずれも12行目で、後続マーカーは出ません。GUIのクリック観測とCLIの診断はそれぞれのホスト条件で得られた結果です。原試行の判定は未検証です。

候補ZIPから `check_stored.py` を取り出し、`python check_stored.py survey.zip` で保存証拠を照合できます。WindowsでCLIも再実行する場合は `--public PUBLIC.pyz --candidate CANDIDATE.pyz` を加えます。使用版のSHA-256と原ログ参照は `index.json` にあります。

# INPUTMOUSEKEY wait without a deadline

These two cases use a zero or negative argument. Each of two isolated Emuera runs per case recorded no continuation during a roughly 703 ms bounded observation. A click on the game surface produced `OBS239` and `DONE239`. The argument was evaluated once. The event filled `RESULT:0..4`, and `RESULT:5` and `RESULTS` retained their sentinels. The Emuera process was terminated after the completion marker was collected.

With the same ERB and configuration under redirected Windows CLI I/O, release 3.0.0 stopped at load with `E_LOAD`. The development build reached the instruction and reported `E_UNSUPPORTED`. Both stopped at line 12 before the continuation markers. The click and the CLI diagnostics come from their respective GUI and redirected hosts. The original verdict remains unverified.

Extract `check_stored.py` and run `python check_stored.py survey.zip` to check the saved evidence. On Windows, add `--public PUBLIC.pyz --candidate CANDIDATE.pyz` to repeat the CLI runs. Engine SHA-256 pins and original log references are in `index.json`.



## 元入力を使ったCLIの再照合 / Replay all six original fixtures

WindowsのPythonで期限あり3件、期限なし2件、引数エラー1件を保存条件から再実行できます。公開3.0.0の保存出力、開発候補f642の停止行・診断・継続範囲を照合し、原出力をZIPに保存します。期限がある3件の本家ではタイムアウト後の続行が観測されています。開発候補のCLIは入力ホスト境界で停止します。本家のマウス操作とタイマーを再実行する手順ではありません。

Use Python on Windows to replay three deadline cases, two waits without a deadline, and one argument fault. The runner compares archived public 3.0.0 output and development build f642's stop lines, diagnostics, and continuation boundaries, then saves the raw streams. For the three deadline cases, the archived Native observations continued after the timeout. The development CLI stops at the input host boundary. This command does not exercise the Native GUI, mouse, or timer.

~~~text
python -I -B evidence/input239-current-02/replay_inputmousekey.py SURVEY.zip PUBLIC.pyz DEVELOPMENT.pyz RECEIPT.zip --survey-sha256 SURVEY_SHA256
~~~

The replay also supports the pinned development candidate beginning with SHA-256 `f8fbe290`. Add `--development-deadline` to compare the three deadline cases with the saved Native RESULT values and continuation. The remaining cases still verify their original argument errors or GUI-only input boundaries.
