# Changelog

[日本語](CHANGELOG.ja.md)

## 1.4.0

We registered the public and measured builds of PyEmuera 3.6.0, linked their history to the original observations and added restoration data.

Of 2,898 main scenarios compared with saved observations from Emuera 1.824+v24, all matched within scope on Windows and 2,896 on Alpine Linux, on both CPython and PyPy. We revisited ten previous Linux differences in real Tk windows. Two still depend on Arial. No case remains unresolved within scope. The totals include earlier observations and count none of the 31 targeted rechecks as additional scenarios.

The separate PyEmuera regression suite has 4,461 tests. Windows passed 4,451 and skipped 10. Linux passed 4,431 and skipped 30. Neither run had failures or errors. The public build inherits the measured results because code, specifications and test assets match.

Switch between native comparisons and product tests in the [version history](compatibility/release-history.html). [Restore the regression suite](harness/fixtures/regression/README.md) · [PyEmuera 3.6.0](https://github.com/Meistertech-JP/PyEmuera/releases/tag/v3.6.0)

## 1.3.0

The offline history and SQLite database now include PyEmuera 3.5.0 comparisons with Emuera and per-test regression results for each OS. The history distinguishes the formal regression build, the build used to check display and input, and the public release. The public release updates the bundled documentation. It inherits the regression and display/input results because the code, specification data and test assets are identical.

Against saved Emuera 1.824+v24 observations, all 2,898 main scenarios matched within scope on Windows. Linux had 2,888 matches and 10 environment differences. These counts apply separately to CPython and PyPy. We rechecked 114 display and input scenarios with a pre-release build (pyz `353945e4…`). Other results carry forward from unchanged execution paths. Four Windows held-key cases used replayed key states on an isolated Tk desktop.

The separate PyEmuera regression suite covers 4,423 test IDs. We ran it on CPython with platform-specific skips. Windows passed 4,413 and skipped 10. Linux passed 4,393 and skipped 30. Neither run had failures or errors.

The new suite keeps all 4,290 regression IDs from 3.2.0 and adds 133. For each of the three builds, all 4,210 restored files matched the corresponding source ZIP.

[registered release history](compatibility/release-history.html) and [formal regression receipts](evidence/version-comparison-3.5.0/2e3f3d6af714835d45b919089637f5d019e8588c9d2cae9bb58b03f6d81ae572/receipts.zip)

The 114 syntax cases and 83 supplemental modes are separate populations. See the [TWAITZERO01 record](evidence/twaitzero01-350/README.md) for its conditions and Native control.

## 1.2.0

- Completed the finite observation scope for all 2,898 main scenarios. Recomparison of saved terminal output matched 2,544 cases; 354 remained unverified by that route and have separate observations, including GUI and stop-state checks. The original scenario verdicts remain unchanged. [Results and scope](docs/en/results.md) · [Additional observation record](evidence/native-v24/main-review06/README.md)
- Follow-up checks cover 684 scenarios with gaps in the initial replay. They draw on original receipts, new Native observations, diagnostic stops and GUI runs. Ten cases have environment-dependent differences. See the [exit dialog comparison](evidence/version-comparison-3.2.0/exit-confirmation/README.md) and [derived ERB files for four pointer cases](evidence/native-v24/main-review06/pointer-replay/README.md).
- Recorded formal regression results for the measured PyEmuera 3.2.0 zipapp: 4,290 IDs selected by full SHA-256. Windows recorded 4,279 PASS and 11 SKIP; Linux recorded 4,263 PASS and 27 SKIP; both recorded zero FAIL and ERROR. [Formal record for the measured build](evidence/version-comparison-3.2.0/review06-c28255cc-formal/summary.json) · [Replay instructions](harness/playlists/README.md)
- Clarified the distinct purposes of compatibility replay, Native re-observation, version comparison, saved-evidence lookup, and PyEmuera product regression. [Developer guide](docs/en/developers.md)

## 1.1.0

- Added versioned observations and case comparisons, and made their evidence searchable from the [case history](compatibility/case-history.html). Original scenario verdicts remain in the ledger.
- Added SQLite generation, regression export, and a common registration format for new runs, observations, comparisons, and corrections.
- Added a [quick start](docs/en/quickstart.md), a [reading guide](docs/en/reading.md), and [developer instructions](docs/en/developers.md).
- Linked the [preservation catalog](preservation/README.md) for 208 historical Emuera distribution archives. Emuera1824+v24 is upload 493.

## 1.0.0

First published survey distribution. It contains the 694-target reference, 2,898 main scenarios, saved observations, and the offline browser.
