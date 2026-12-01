# CLIENTWIDTH・CLIENTHEIGHT

同じERB・設定を使用したWindowsでの比較です。本家GUIの隔離実行2回では760×461を記録しました。PyEmuera 3.0.0と3.1.0.dev1は、クラシックコンソールの各2回で自身のクライアント領域の実測値640×450を返し、リダイレクト実行の各2回では5行目で `E_PLATFORM` を返しました。寸法はホスト条件に依存します。本家の自然終了は観測範囲外です。原試行の判定は `blocked` のままです。

ZIPから `check_stored.py` を取り出し、`python check_stored.py survey.zip` を実行すると、保存ログ・元fixture・コンソール寸法を照合できます。Windowsで実機再実行する場合は、ZIPを展開して次を実行します。エンジンのSHA-256は `index.json` にあります。

# CLIENTWIDTH and CLIENTHEIGHT

This Windows comparison uses identical ERB and settings. Two isolated Native GUI runs returned 760×461. Two classic-console runs per PyEmuera build returned their own observed client dimensions of 640×450. Two redirected runs per build stopped at line 5 with `E_PLATFORM`. Dimensions depend on the host. Natural Native exit was outside the observation scope. The historical verdict remains `blocked`.

Extract `check_stored.py` and run `python check_stored.py survey.zip` to verify the archived streams, fixtures and console dimensions. To repeat the live Windows comparison, extract the ZIP and use the following commands. Engine SHA-256 pins are in `index.json`.

```powershell
python -B evidence/cliconsole228-current/replay.py --survey . --native NATIVE.exe --public PUBLIC.pyz --candidate CANDIDATE.pyz --lock-dir LOCK_DIRECTORY --out NEW_NATIVE_AND_PIPE_DIRECTORY
python -B evidence/cliconsole228-host-replay-followup/replay_conhost.py --prior-runs NEW_NATIVE_AND_PIPE_DIRECTORY --public PUBLIC.pyz --candidate CANDIDATE.pyz --lock-dir LOCK_DIRECTORY --out NEW_CONSOLE_DIRECTORY
```

