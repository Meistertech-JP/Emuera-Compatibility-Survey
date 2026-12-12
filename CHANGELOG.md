# Changelog

[日本語](CHANGELOG.ja.md)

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
