# PyEmuera 3.2.0 reference GUI rendering improvements

[日本語](README.ja.md)

All four replay playlists ran on Windows 10 with CPython 3.12.10 against the candidate with improved GUI rendering. The [summary](summary.json) identifies the engine and source ZIP by SHA-256. The [3.1.0 and 3.2.0 comparison](../README.md) links to the earlier measurements and reruns.

Each host ran the fixed TouhouSpellRPG v0.2.0-alpha2 route three times in alternating order. The bundled prototype and this candidate reached dialogue page 2 in medians of 0.996 and 0.318 seconds. The median times from default battle action confirmation to the second turn's command bar were 4.233 and 3.035 seconds. The previous prototype battle median was 2.7165 seconds. See the [measurements](paired-measurements.json) for inputs, screen observations and per-run capture intervals, and the [diagnostic profile](diagnostic-profile.json) for internal timings.

Both hosts produced the same eleven mouse input results and the same game state at five input waits. The candidate's actual window also showed Master Spark and the ice attack and returned to battle after a left-click skip. [Game-state and screen observations](battle-acceptance.json) · [Offline browser](../../../docs/survey-browser.html)

## Replay playlists

- [Main scenarios](main.jsonl) and [condition-level comparison and output hashes](main-runs.jsonl)
- [Formal regression](regression.jsonl)
- [Syntax](syntax.jsonl) and [captured output, diagnostics and logs](syntax-captures.zip)
- [Supplemental modes](supplemental.jsonl)

The main replay process ended before completing all conditions. The completed outputs were verified byte for byte and only unfinished conditions were executed with the same engine. [Continuation record](main-resume.json)

The first formal run returned 4,091 passes, 8 skips and 2 errors. Two batch tests failed before starting cmd.exe because the isolated desktop omitted ComSpec. Rerunning both IDs with the same product and source bytes and the standard ComSpec restored produced two passes. [Batch test follow-up](formal-followup.json)
