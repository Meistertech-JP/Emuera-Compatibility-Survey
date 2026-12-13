# Compatibility baseline for PyEmuera 3.5.0 development

[日本語](../ja/compatibility-baseline.md) · [Replay guide](../../harness/playlists/README.md)

Preserve the historical Survey 1.2.0 record at `a2323fe389974e2b40233cc47d874c3ae518ceab`; the registered PyEmuera 3.5.0 record is separate.

The separate PyEmuera regression suite covers 4,423 test IDs. We ran it on CPython with platform-specific skips. Windows passed 4,413 and skipped 10. Linux passed 4,393 and skipped 30. Neither run had failures or errors. [registered release history](../../compatibility/release-history.html) and [formal regression receipts](../../evidence/version-comparison-3.5.0/2e3f3d6af714835d45b919089637f5d019e8588c9d2cae9bb58b03f6d81ae572/receipts.zip)

```sh
python -B tools/check_350_inheritance.py
```

The check counts sorted unique identifiers and hashes their UTF-8 encoding with a trailing LF per line. Typed targets include kind and name. The five populations are 694 targets, 3,359 requirements, 2,898 main scenarios, 114 syntax cases and 83 supplemental modes.

- The [222 historical cases](../../evidence/version-comparison-3.2.0/fixture-readback/summary.json) exclude 163 target readbacks and 6 label readbacks from 391 rows. They include 84 retained observation boundaries. They overlap [684 native follow-ups](../../evidence/native-v24/main-review06/README.md) by 103 IDs. Join by ID and keep each input, condition and observation distinct.
- On each OS, terminal comparison matched 2,544 cases. Each of the 354 remaining IDs has a follow-up record. The defined observation scopes cover all 2,898 through GUI, diagnostic stops and other evidence. Limit the ten environment differences to their recorded conditions. Inspect a route with `python -B tools/replay_survey.py main --mode evidence --case ABS01`.
- Emuera 1.824+v24 supplies the oracle. Keep default `compatibility` separate from explicit `versions`. The 4,290 product tests are a separate suite. Translation, JSONL transport and GUI-specific preferences belong in product tests.

| Change | Check |
|---|---|
| Loading, expressions, variables and calls | Syntax, reachability, evaluation order and count, aliases, diagnostics, prior effects, RNG and saves |
| Rendering, history and input | Logical lines, colors, pixels, composition, hit points, input types, waits, timing and alternative observations |
| Commands, configuration and restart | Action availability, save and cancel, title return, locked options, macro and log side effects |

Reuse cited observations only when inputs, relevant behavior and required coverage remain valid. Rerun affected routes and append engine identity, inputs, environment, raw results and reasons for differences. Preserve historical verdicts. Compare the entire main set and run all product regressions on both operating systems at final integration.
