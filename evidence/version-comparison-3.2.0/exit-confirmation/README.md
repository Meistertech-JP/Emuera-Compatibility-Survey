# Native exit confirmation comparison

[日本語](README.ja.md) · [Version comparison](../README.md)

Case `GUI-EXIT-CONFIRMATION`. On a private Windows desktop, the probe invoked File → Exit in both Emuera1824+v24 and the PyEmuera 3.2.0 reference GUI, read the displayed controls, icon style and default button, and exercised the buttons and keyboard separately.

| Observation | Emuera1824+v24 | Patched PyEmuera 3.2.0 candidate |
| --- | --- | --- |
| Caption | 終了 | 終了 |
| Message | ゲームを終了します | ゲームを終了します |
| Buttons | OK / キャンセル | OK / キャンセル |
| Cancel | Window stays open | Window stays open at the same pending input |
| Icon and default button | No icon, OK | No icon, OK |
| Escape and the dialog's close button | Window stays open | Window stays open at the same pending input |
| OK or Enter | Confirms exit, with process exit code 0 | Confirms exit, with runtime exit code 0 |
| Main window close button | Exits without prompting | Exits without prompting |
| Files before and after exit | Save and log bytes match | Save and log bytes match. The edited macro is written |

The previous reference GUI displayed `終了しますか？`. The existing regression covered the engine's exit action. The corresponding native source is MainWindow.cs lines 480–486 for the menu action and 669–681 for form closing. The canonical survey records link this GUI observation to the process-exit boundary.

[Observations, fixture hashes, and build identities](result.json) · [Native Cancel invocation](native-cancel.txt) · [Native OK invocation](native-ok.txt)

## Replay

Use Windows with Japanese display text and Python 3.11 or later with Tk. From the survey root, pass the folder extracted from the PyEmuera runtime ZIP. The probe reads the pinned executable from the survey's original Emuera archive and saves its results in a fresh directory.

```powershell
python -B evidence/version-comparison-3.2.0/exit-confirmation/private_desktop.py --runtime "extracted-runtime-folder" --out "results-folder"
```
