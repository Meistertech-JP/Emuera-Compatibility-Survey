# TWAITZERO01 and forced waits with a zero duration

[日本語](README.ja.md) · [Main follow-ups](../native-v24/main-review06/README.md) · [Original observations](../twaitzero-observation-20261117/README.md) · [History](../../compatibility/case-history.html)

**In normal play, `TWAIT 0,1` stays suspended with no input or ordinary Enter.** Both the PyEmuera 3.2.0 release and the 3.5.0 candidate matched saved Emuera 1.824+v24 observations. The probes found no regression. With `TWAIT 0,0`, Enter advances execution.

| Condition | Saved native evidence | Both builds, four environments each |
|---|---|---|
| 0,1 with no input | [Checkpoint log](../native-v24/main-review06/twait-zero-suspension-followup.zip) ends before the wait | No following marker within 3.25 seconds |
| 0,1 with 42 and Enter | [Screen about three seconds after posting](../twaitzero-observation-20261117/raw/native-after-input-crop.png) shows the preceding marker only | No following marker within 3.25 seconds |
| 0,0 with Enter alone | [Control log](controls/flag-0/native-outputlog.bin) includes the following marker | Continued and exited with code 0 |
| 0,1 with Enter alone | [Control log](controls/flag-1/native-outputlog.bin) ends at the preceding marker | No following marker within five seconds |

Only the presence of the before and after markers was compared. The native no-input run used two extra OUTPUTLOG statements. The saved image for 42 and Enter was read visually. It cannot establish input consumption. The Enter controls use the ERB and settings from the [saved native pair](../twaitzero-observation-20261117/controlled-evidence.zip). The CLI used piped input. The observer stopped 24 suspended trials and eight trials continued. The comparison excludes natural termination, precise timing, message skipping and other input methods.

In the native source, GameProc/Function/Instraction.Child.cs lines 641–648 set InputType.Void for a nonzero second argument. GameView/EmueraConsole.cs lines 477–487 arm a timer only for positive durations and lines 853–854 ignore ordinary Enter in this state. These branches and the measured observations explain why automatic resumption is not required.

The historical different_scoped verdict and incomplete terminal comparison remain unchanged. The 3.2.0 follow-up recorded implementation_fixed with build 190b050f. The new observations cover release 091f916d and candidate f6f46e8a on Windows and Linux, each with CPython and PyPy. The four TWAITZERO01_ conditions in the [registry](../../compatibility/records.jsonl) link to one historical case under REQ0123. The main set still contains 2,898 cases.

## Verify and replay

Run the following from the Survey root to check the saved logs, image hash, 32 receipts, marker values and their registration. The verifier does not perform OCR.

```text
python -B evidence/twaitzero01-350/verify.py
```

For a fresh replay copy [probe.py](probe.py) and [control.py](control.py) into an empty directory. Add twait-fixture.zip from the native checkpoint archive above and the original controlled-evidence.zip. Place the two PyEmuera.pyz files in the 3.2.0 and 3.5.0 subdirectories respectively. Choose a new output directory for each interpreter. Both probes verify the engine hashes and use temporary games. Observation starts after detecting the preceding marker and sending any specified input. Startup is recorded separately.

```text
python -B -I -S probe.py output
python -B -I -S control.py output
```
