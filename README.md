# Emuera compatibility survey

[日本語](README.ja.md)

Emuera runs variants written in ERB and CSV. This repository records how selected commands, functions, and syntax behaved on Emuera 1.824 +v24, and compares those observations with PyEmuera where a comparison was made. It is a reference for ERB authors and for people implementing a compatible engine. It does not distribute game variants.

The initial ledger contains 694 typed targets, 2,898 main scenarios, 3,359 requirements, 114 separate grammar cases, and 16 supplemental items. Later records keep the original scenario verdicts and add versioned runs, saved observations, and comparisons. A shared run can supply records for several cases, so a row count is not a count of process launches.

Survey 1.2.0 is a pre-release candidate. The zipapp and source ZIP SHA-256 values identify the formal product regression IDs. The latest formal regression record gives the results and the reasons for each skip on Windows and Linux. [Changelog](CHANGELOG.md) · [Regression inventory](cases/regression-inventories/index.json) · [Latest formal regression record and its SHA-256](evidence/version-comparison-3.2.0/review06-latest-formal.json)

The 3.2.0 review-05 Native replay records cover main scenarios, syntax and supplemental modes on Windows and Linux. The 222 follow-up cases also cover GUI behavior and side effects before a stop. The two cases marked partial or unverified in the earlier ledger were followed up in the real GUI by comparing held and released key states. [Native-based playlist replays](evidence/native-v24/playlist-replays-review05/README.md) · [Earlier verdicts for the 222 cases](evidence/version-comparison-3.2.0/review-05-03f8e194/m3-case-review.jsonl) · [Real GUI follow-up for the two cases](evidence/review05-warm-key-real-gui/README.md)

Review-06 completes the finite observation criteria for the 684 main cases left unverified by terminal replay. Each case keeps its earlier verdict and shows the saved Native records, new observations, or actual GUI comparisons that support the result. [Reading the follow-up](evidence/native-v24/main-review06/README.md)

Compatibility verdicts use saved Emuera 1.824+v24 observations. GUI comparisons cover input and rendering behavior observable in Emuera. Rendering performance measurements can use the same operations in both engines, with the environment and measurement conditions recorded. PyEmuera-specific features, such as loading translation settings and the JSONL protocol, belong to the separate product regression playlist.

[Native exit confirmation comparison](evidence/version-comparison-3.2.0/exit-confirmation/README.md)

## Start here

| If you want to | Open |
| --- | --- |
| Look up a command, function, or syntax rule | [Command reference](docs/survey-browser.html) |
| Read a saved Emuera result and its evidence | [Saved observations](evidence/native-oracle-20261117/docs/native-oracle.html) and [evidence collections](docs/en/collections.md) |
| Compare behavior across engine versions | [Case history](compatibility/case-history.html) |
| Test an implementation against saved Emuera 1.824+v24 observations | [Compatibility replay](harness/playlists/README.md) |
| Compare PyEmuera 3.1.0 with the 3.2.0 candidate | [All-case replay and observation coverage](evidence/version-comparison-3.2.0/README.md) |
| Inspect one case’s conditions | [Case data](cases/README.md) and [case reader](tools/CASE_READER.md) |
| Replay an entire test population | [Four playlists and their commands](harness/playlists/README.md) |
| Run or replay a comparison yourself | [Harness](harness/README.md) |
| Search the records or extract regression assets | [Developer guide](docs/en/developers.md) |
| Register a new observation | [Registration](docs/en/developers.md#register-an-observation) |
| Follow an older survey record | [Evidence collections](docs/en/collections.md) and [historical distributions](preservation/README.md) |

Extract the distribution and open [`index.html`](index.html). The page links to the reference, case history, glossary, and selected evidence without a local server. [Quick start](docs/en/quickstart.md) walks through a search for `PRINTW`, the language button, a case, a version comparison, and an evidence file.

The [reading guide](docs/en/reading.md) explains targets, requirements, cases, runs, observations, comparisons, and evidence, including original verdicts and later observations. [Provenance](docs/en/provenance.md) states which records are in this distribution and which originals are retained elsewhere.

## What is included

The [command reference](docs/survey-browser.html) has bilingual descriptions, syntax, examples, and expected effects for the 694 targets. Saved captures can be pinned while you read a comparison. The [case history](compatibility/case-history.html) shows conditions and observations for Native Emuera, the public PyEmuera 3.0.0 release, and identified development builds.

The historical scenario ledger records 1,711 scoped matches, 1,071 scoped differences, 99 unverified scenarios, and 17 scenarios blocked or short of evidence. Target-level decisions are a separate count. [How to read the results](docs/en/results.md) gives both breakdowns and the limits of each one.

`python -B tools/query.py SET` looks up one exact target name or case ID and prints UTF-8 JSON. The command checks the records it returns. Exit 0 means the lookup finished. It does not mean the case passed. The [developer guide](docs/en/developers.md) has the command output and the SQLite, regression, and registration commands.

## Scope

The survey is separate from PyEmuera. Compared builds are identified in the [environment record](manifests/environment.json). The [method note](docs/en/method.md) describes the finite comparison and the Windows GUI conditions. The [harness](harness/README.md) covers selected expression plans and saved replays. It does not reproduce every historical run.

The [MIT License](LICENSE) applies to original verification material and editorial contributions in this repository. Third-party sources and their terms are listed in the [component notices](LICENSES/README.md). The pinned Emuera 1.824 +v24 archive is accompanied by its [distribution notice](vendor/emuera/README.md).

## Release 1.1.0

Changes since [1.0.0](https://github.com/Meistertech-JP/Emuera-Compatibility-Survey/releases/tag/v1.0.0):

- The [case history](compatibility/case-history.html) shows observations, comparisons, and evidence by engine version. The ledger retains the original scenario verdicts.
- Added SQLite database generation, regression export, and a common format for registering new runs, observations, comparisons, and corrections.
- The [quick start](docs/en/quickstart.md), [reading guide](docs/en/reading.md), and [developer guide](docs/en/developers.md) explain how to use the survey.
- The [preservation catalog](preservation/README.md) lists 208 historical Emuera distribution archives. The survey baseline, Emuera1824+v24, is upload 493.

See the [changelog](CHANGELOG.md) for the release history.
