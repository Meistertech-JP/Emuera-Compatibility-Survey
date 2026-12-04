# Changelog

[日本語](CHANGELOG.ja.md)

## 1.2.0 pre-release candidate

- Replay all 2,898 main scenarios, the product release suite, 114 grammar cases, or 83 modes across 16 supplemental items. The release suite selects its IDs and test assets by zipapp SHA-256. [Replay instructions](harness/playlists/README.md)
- Look up the original inputs and saved observations for grammar and supplemental tests by case ID. Build the Japanese/English browser and SQLite database from the canonical JSON and JSONL files. [Search and rebuild](docs/en/developers.md)
- Compare the released 3.1.0 build with the 3.2.0 click-input candidate. For 222 main scenarios the observations do not establish the value after the target operation. Nine reference GUI fixtures also have saved native graphics and mouse-input evidence. [Scope and receipts](evidence/version-comparison-3.2.0/README.md)

- The previous frozen build (`2747acdd…`) ran 4,098 formal regression IDs (PASS / SKIP / FAIL / ERROR: 4085 / 8 / 2 / 3). [Candidate results and hashes](evidence/version-comparison-3.2.0/final-candidate/README.md)

The distributed candidate `5206bbd7…` has 4,098 formal IDs and 22 separate characterization IDs. [Viewport assets and GUI status acceptance](evidence/version-comparison-3.2.0/scoped-acceptance/README.md)

## 1.1.0

- Added versioned observations and case comparisons, and made their evidence searchable from the [case history](compatibility/case-history.html). Original scenario verdicts remain in the ledger.
- Added SQLite generation, regression export, and a common registration format for new runs, observations, comparisons, and corrections.
- Added a [quick start](docs/en/quickstart.md), a [reading guide](docs/en/reading.md), and [developer instructions](docs/en/developers.md).
- Linked the [preservation catalog](preservation/README.md) for 208 historical Emuera distribution archives. Emuera1824+v24 is upload 493.

## 1.0.0

First published survey distribution. It contains the 694-target reference, 2,898 main scenarios, saved observations, and the offline browser.
