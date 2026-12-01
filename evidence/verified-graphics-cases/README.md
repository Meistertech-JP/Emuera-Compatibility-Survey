# Saved graphics observations

These 24 comparisons pair two identical Emuera1824+v24 histories with the saved standard output and diagnostics from PyEmuera 3.0.0. The public PyEmuera replay reproduced the saved byte streams and exit codes. Each batch contains exactly one case. See the links in the scenario viewer for the original inputs and observations.

The Emuera histories show completion markers or an error at the indicated ERB line. The native process's natural exit was outside the recording scope. PyEmuera diagnoses the graphics operation before the target body runs. The comparison describes this difference in execution and diagnostic boundaries. Pixel output and rendering equivalence are outside its scope.

From the extracted survey directory, run `python tools/verify_graphics_cases.py --root .` to recalculate the comparison from the preserved input pins, histories and replay receipt.
