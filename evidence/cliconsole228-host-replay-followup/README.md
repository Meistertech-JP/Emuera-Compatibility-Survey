# CLIENTWIDTH / CLIENTHEIGHT

The original fixture and config were replayed on the Native GUI, an explicit classic console and redirected CLI streams. Native reported 760×461. Both PyEmuera builds reported their measured console size of 640×450 and rejected the redirected call with E_PLATFORM on line 5. Dimensions depend on the host.

```powershell
python -B evidence/cliconsole228-host-replay-followup/replay.py --survey . --native <exe> --public <3.0.0-pyz> --candidate <3.1.0.dev1-pyz> --lock-dir <shared-lock> --out <new-first-output>
python -B evidence/cliconsole228-host-replay-followup/replay_conhost.py --prior-runs <first-output> --public <3.0.0-pyz> --candidate <3.1.0.dev1-pyz> --lock-dir <shared-lock> --out <new-console-output>
```
