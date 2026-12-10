# Changelog

[日本語](CHANGELOG.ja.md)

## 1.2.0 pre-release candidate

- Replay all 2,898 main scenarios, the product release suite, 114 grammar cases, or 83 modes across 16 supplemental items. The release suite selects its IDs and test assets by zipapp SHA-256. [Replay instructions](harness/playlists/README.md)
- Look up the original inputs and saved observations for grammar and supplemental tests by case ID. Build the Japanese/English browser and SQLite database from the canonical JSON and JSONL files. [Search and rebuild](docs/en/developers.md)
- The initial 3.1.0 and 3.2.0 version comparison left the state after the target operation unobserved in 222 cases. Review-05 preserves those records and adds observations of the state reached or the diagnostic and side effects before a Native stop. Two real GUI cases cover both held and released keys. [Original version comparison](evidence/version-comparison-3.2.0/README.md) · [Follow-up for the 222 cases](evidence/version-comparison-3.2.0/review-05-03f8e194/m3-case-review.jsonl) · [Held-key observations](evidence/review05-warm-key-real-gui/README.md)

- Nine reference GUI conditions were checked against stored Native images and mouse input. [Initial GUI comparison](evidence/version-comparison-3.2.0/README.md)
- Added separate playlists for checks against saved Emuera observations and PyEmuera product regression tests. Earlier build results remain available. [Regression results by build](evidence/version-comparison-3.2.0/final-candidate/README.md)

## 1.1.0

- Added versioned observations and case comparisons, and made their evidence searchable from the [case history](compatibility/case-history.html). Original scenario verdicts remain in the ledger.
- Added SQLite generation, regression export, and a common registration format for new runs, observations, comparisons, and corrections.
- Added a [quick start](docs/en/quickstart.md), a [reading guide](docs/en/reading.md), and [developer instructions](docs/en/developers.md).
- Linked the [preservation catalog](preservation/README.md) for 208 historical Emuera distribution archives. Emuera1824+v24 is upload 493.

## 1.0.0

First published survey distribution. It contains the 694-target reference, 2,898 main scenarios, saved observations, and the offline browser.
