# Emuera Compatibility Survey

[日本語](README.ja.md)

This reference documents how Emuera 1.824+v24 runs ERB commands, functions and syntax. Look up an example or compare your own implementation with observations from the original engine. Extract this ZIP and open [`index.html`](index.html) to browse the reference and [version history](compatibility/release-history.html) offline.

## Survey 1.4.0 · PyEmuera 3.6.0

Extract the entire [Emuera-Compatibility-Survey-1.4.0.zip](https://github.com/Meistertech-JP/Emuera-Compatibility-Survey/releases/tag/v1.4.0) and open [index.html](index.html) to browse offline.

Of 2,898 main scenarios compared with saved observations from Emuera 1.824+v24, all matched within scope on Windows and 2,896 on Alpine Linux, on both CPython and PyPy. We revisited ten previous Linux differences in real Tk windows. Two still depend on Arial. No case remains unresolved within scope. The totals include earlier observations and count none of the 31 targeted rechecks as additional scenarios.

The separate PyEmuera regression suite has 4,461 tests. Windows passed 4,451 and skipped 10. Linux passed 4,431 and skipped 30. Neither run had failures or errors. The public build inherits the measured results because code, specifications and test assets match.

Switch between native comparisons and product tests in the [version history](compatibility/release-history.html). [Restore the regression suite](harness/fixtures/regression/README.md) · [PyEmuera 3.6.0](https://github.com/Meistertech-JP/PyEmuera/releases/tag/v3.6.0)

## Start here

| To… | Open… |
| --- | --- |
| Look up a command, function, or syntax rule | [Bilingual command reference](docs/survey-browser.html) |
| Follow a guided search and open a case | [Quick start](docs/en/quickstart.md) |
| Understand verdicts, observations, and limits | [Results](docs/en/results.md) and [reading guide](docs/en/reading.md) |
| Test an implementation against saved Emuera observations | [Replay playlists](harness/playlists/README.md) |
| Run the PyEmuera product regression suite | [Regression fixture guide](harness/fixtures/regression/README.md) |
| Search records, build SQLite, or register an observation | [Developer guide](docs/en/developers.md) |
| Find Native values and input conditions | [Saved observations](evidence/native-oracle-20261117/docs/native-oracle.html), [case data](cases/README.md) and [lookup examples](tools/CASE_READER.md) |

## PyEmuera 3.5.0 registered results

For [PyEmuera 3.5.0](https://github.com/Meistertech-JP/PyEmuera/releases/tag/v3.5.0), the history distinguishes three builds. The public release updates the bundled documentation. It inherits the regression and display/input results because the code, specification data and test assets are identical.

Against saved Emuera 1.824+v24 observations, all 2,898 main scenarios matched within scope on Windows. Linux had 2,888 matches and 10 environment differences. These counts apply separately to CPython and PyPy. We rechecked 114 display and input scenarios with a pre-release build (pyz `353945e4…`). Other results carry forward from unchanged execution paths. Four Windows held-key cases used replayed key states on an isolated Tk desktop.

The separate PyEmuera regression suite covers 4,423 test IDs. We ran it on CPython with platform-specific skips. Windows passed 4,413 and skipped 10. Linux passed 4,393 and skipped 30. Neither run had failures or errors.

[registered release history](compatibility/release-history.html) and [formal regression receipts](evidence/version-comparison-3.5.0/2e3f3d6af714835d45b919089637f5d019e8588c9d2cae9bb58b03f6d81ae572/receipts.zip)

The 114 syntax cases and 83 supplemental modes are separate populations. See the [TWAITZERO01 record](evidence/twaitzero01-350/README.md) for its conditions and Native control.

## Survey 1.2.0 results

The survey covers 694 typed targets, 2,898 main scenarios and 3,359 requirements. It also includes 114 grammar cases and 16 supplemental items with 83 execution modes.

Comparing saved PyEmuera 3.2.0 terminal output with Native Emuera gave 2,544 matches. Terminal output alone left 354 cases unverified. GUI, input and stop-state observations completed the required checks for all 2,898 scenarios. These include [10 differences due to fonts and display metrics](docs/en/results.md).

The formal PyEmuera 3.2.0 regression record cited here covers 4,290 IDs for the measured zipapp `72db890058df19c6b98e8571809231c1b1691dc6b86bbe04413088067ead0ea6`. It recorded 4,279 PASS, 11 SKIP, 0 FAIL, and 0 ERROR on Windows, and 4,263 PASS, 27 SKIP, 0 FAIL, and 0 ERROR on Linux. SKIP counts reflect platform and available facilities and are not passes. See the [formal regression record for the measured build](evidence/version-comparison-3.2.0/review06-c28255cc-formal/summary.json), [inventory index](cases/regression-inventories/index.json), and [replay instructions](harness/playlists/README.md).

The original PyEmuera 3.0.0 comparison remains available with its recorded conditions and verdicts (1,711 scoped matches, 1,071 differences, 99 unverified and 17 blocked or missing evidence).

## Survey Results for Other Independent Implementations

| Implementation | Matches | Differences | Unverified | Execution or observation unavailable |
| --- | ---: | ---: | ---: | ---: |
| emuera-rs v0.2.2 (Linux CLI) | 2,515 | 416 | 81 | 83 |

- In the UTF-16 surrogate test, Native Emuera reaches the completion marker. emuera-rs stops at the regular-expression check.
- After an invalid `x` in the timed one-character numeric input test, the Linux CLI stops. Native Emuera and the emuera-rs Windows GUI both accept the next input, `7`.

[Case results and reproduction](comparisons/emuera-rs/v0.2.2/README.md) · Measured against the frozen Survey revision `70520264`.

[shihou1115/emuera-rs](https://github.com/shihou1115/emuera-rs)

Thank you for using the Emuera Compatibility Survey.

## How to use the records

The command reference describes the finite scope of each target and links to cases and evidence. The [case history](compatibility/case-history.html) separates conditions, observations, comparisons, and their evidence by identified build. The [reading guide](docs/en/reading.md) explains why later observations supplement rather than replace an original verdict. For preserved observations, browse [evidence collections](docs/en/collections.md) and [provenance](docs/en/provenance.md).

Use `compatibility` to compare against saved Native observations, `native` to run Emuera again, `versions` to compare builds and `evidence` to read saved results. The separate `regression` playlist runs PyEmuera product tests. For other engines, see the `--adapter` example in the [replay guide](harness/playlists/README.md).

`python -B tools/query.py SET` looks up an exact target name or case ID and prints UTF-8 JSON. Exit code 0 means the lookup completed; it does not mean the case passed. SQLite generation, evidence lookup, and registration are covered in the [developer guide](docs/en/developers.md).

The [environment record](manifests/environment.json) identifies compared builds. The [method note](docs/en/method.md) describes the finite comparison and GUI conditions. The harness covers selected expression plans and saved replays; it does not reproduce every historical run.

## License and history

The [MIT License](LICENSE) applies to original verification material and editorial contributions in this repository. Third-party sources and their terms are listed in [component notices](LICENSES/README.md). The pinned Emuera 1.824 +v24 archive has a separate [distribution notice](vendor/emuera/README.md).

See the [changelog](CHANGELOG.md) for release history.
