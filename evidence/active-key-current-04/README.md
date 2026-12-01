# GETKEY・GETKEYTRIGGERED のキー状態

本家GUIの保存観測は、2つのERBそれぞれ2走です。前面ウィンドウでキー65が解放されていた条件で、キー番号 `-1`・`256`・`65` の各式が引数を一度評価して0を返し、`RESULT` を維持し、後続の `DONE` に到達しました。

同じERBと設定をWindowsのリダイレクトCLIに与えると、公開3.0.0と開発版はいずれも13行目で `E_PLATFORM` を出し、後続に到達しませんでした。このリダイレクト試験の後、同じ入力で [前面・キー解放時の3者比較](../active-key-foreground/README.md) を行い、保存ログが一致しました。公開版の別の解放後観測は該当する2ケースに表示します。原試行の未検証判定は維持しています。

ZIPから `check_stored.py` を取り出して `python check_stored.py survey.zip` で保存観測を照合できます。WindowsのリダイレクトCLIも再実行する場合は `--public PUBLIC.pyz --candidate CANDIDATE.pyz` を加えます。

# GETKEY and GETKEYTRIGGERED key state

The saved Native GUI evidence contains two runs per ERB. With the game in the foreground and key 65 released, the three tested key numbers, `-1`, `256`, and `65`, evaluated the operand once, returned 0, preserved `RESULT`, and reached `DONE`.

With the same ERB and settings under redirected Windows CLI I/O, both PyEmuera builds stopped at line 13 with `E_PLATFORM`. A later [foreground key-release comparison](../active-key-foreground/README.md) used the same inputs and produced identical saved logs in all three engines. A separate public-build release-phase observation is available for its two related cases. The historical verdicts remain unverified.

Extract `check_stored.py` and run `python check_stored.py survey.zip` to check the saved observations. On Windows, add `--public PUBLIC.pyz --candidate CANDIDATE.pyz` to repeat the redirected CLI runs.

