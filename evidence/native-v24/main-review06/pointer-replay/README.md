# Replaying the four pointer coordinate cases

[日本語](README.ja.md)

The four UIQUERY237 cases exercise the expression and command forms of MOUSEX and MOUSEY. The [index](index.json) identifies the conditions, Native logs and executable hashes. The pointer/ directory within the [original captures](../alternate-captures.zip) records the Windows and Linux observations and the Native window geometry.

The [X-axis ERB](native-x.ERB) and [Y-axis ERB](native-y.ERB) are the original bytes used to measure the Native window. The probe kept both ERB filenames from each expression fixture and replaced the final QUIT with WAIT after the last OUTPUTLOG. Replay checks that the same edit generates the recovered bytes from the shipped playlist. The two command cases apply the same edit in fresh run directories to observe the values before the wait.

Extract the Survey ZIP and the corresponding PyEmuera 3.2.0 runtime ZIP to separate directories. With a Python that supports Tcl/Tk, run this from the extracted Survey root. Choose a new output directory.

    python -B -X utf8 evidence/native-v24/main-review06/pointer-replay/replay.py --runtime ../PyEmuera-3.2.0-runtime --out ../pointer-results

On Windows, the tool starts the bundled Native executable and the PyEmuera reference GUI in isolated desktops without switching desktops or sending keyboard or mouse input. On Linux, run with a working Tk display, including Xvfb if required. The Linux replay uses the included Windows Native observations. Use --lock-dir to supply an existing shared lock directory when coordinating with another Survey checkout.

Coordinates depend on the position and height of each window. The Native check uses measured client geometry, and the reference GUI check uses the actual host replies and the viewport height. For each case the tool checks both values, A=0, the completion marker, and the RESULT destination. The expression preserves 701 and the command writes the coordinate.

The output directory contains report.json and per-case logs, window observations and GUI messages. The Native capture ends at the final wait.
