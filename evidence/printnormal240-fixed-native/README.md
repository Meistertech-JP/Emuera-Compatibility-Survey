# PRINTNORMAL240 固定入力での待機解除

元のケースに対応するERBと設定で、本家を隔離デスクトップで2回実行しました。8段階それぞれで事前ログを採取し、各段階で対象プロセスの入力欄に空のReturnを送りました。最終本家ログは2回とも保存ログと同一です。公開3.0.0と現行候補は、空行8行を標準入力に渡して各1回実行しました。端末の入力プロンプトを表示上の差として区別すると、登録6件の解除後のマーカーと状態値が本家と一致しました。

本家の自然終了、タイミングの一致、過去の本家起動時に使用した入力の同一性は、この記録では確定していません。本家と各CLIの生ログを同梱しています。

# PRINTNORMAL240 wait resumption with fixed inputs

Native Emuera ran twice on isolated desktops with the case fixture and configuration. At each of the eight waits we saved the log before posting an empty Return to the process-owned input control. Both final Native logs were byte-identical to the archive. The public 3.0.0 and current CLI builds each received eight empty lines on standard input. Once the printed CLI prompt is accounted for, the six registered cases have the same resumption markers and state values as Native.

Native natural exit, equivalent interactive timing and the historical Native launch's input digests remain unconfirmed. Raw Native and CLI logs are included.

展開したディレクトリのルートで保存証拠を照合できます。 From the extracted survey root, check the stored evidence:

```text
python -I -B evidence/printnormal240-fixed-native/check_stored.py SURVEY_ZIP
```

本家の再実行器は元の調査候補v84のSHA-256を固定しています。 The Native replay tool expects the pinned v84 survey ZIP.

```text
python -I -B evidence/printnormal240-fixed-native/replay_native.py SURVEY_V84_ZIP NATIVE_EXE SHARED_LOCK_DIRECTORY NEW_OUTPUT_DIRECTORY
```
