# Foreground input and window state

The same ERB and settings were used on a dedicated Windows desktop with Emuera1824+v24 and PyEmuera 3.1.0.dev1. For each case the two runs wrote identical bytes to `emuera.log`. GETKEY and GETKEYTRIGGERED compare operand evaluation and RESULT with the key released. ISACTIVE compares the value with the window in the foreground.

The Windows classic console was observed in the foreground immediately before and during the candidate run. On the native engine the ERB ISACTIVE result and the foreground-only operand side effect establish the observed condition. External foreground samples were unavailable for the native run. The native process was stopped after the final log was captured, so a natural exit code was not observed.

To repeat on Windows, stage the indexed inputs at their relative names and create an empty CSV folder. Run each engine with its window in the foreground on a dedicated input desktop. Use the native GUI and a visible classic console for PyEmuera. Collect the recorded markers without sending keys. Check saved evidence from the extracted survey root with `python -B evidence/uiquery237-foreground/verify.py`.
