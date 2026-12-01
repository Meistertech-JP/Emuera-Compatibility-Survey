# CLIENTWIDTH / CLIENTHEIGHT

元のfixture・設定で本家GUI、明示的なクラシックコンソール、リダイレクトしたCLIを再実行した。本家GUIは760×461を返した。PyEmuera両版はクラシックコンソールで自身の実測値640×450を返し、リダイレクト時は5行目でE_PLATFORMを返した。寸法は実行したホストに依存する。

```powershell
python -B evidence/cliconsole228-host-replay-followup/replay.py --survey . --native <exe> --public <3.0.0-pyz> --candidate <3.1.0.dev1-pyz> --lock-dir <shared-lock> --out <new-first-output>
python -B evidence/cliconsole228-host-replay-followup/replay_conhost.py --prior-runs <first-output> --public <3.0.0-pyz> --candidate <3.1.0.dev1-pyz> --lock-dir <shared-lock> --out <new-console-output>
```
