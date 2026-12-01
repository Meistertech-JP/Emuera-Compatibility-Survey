# Provenance and what you can verify

[日本語](../ja/provenance.md) · [Overview](../../README.md) · [Legacy references](results.md#legacy-references)

This distribution contains the survey records, the offline browser, and the evidence files linked from the case ledger. A SHA-256 in those records identifies a retained byte sequence. It does not, by itself, establish who produced the file or that two files have the same meaning.

## Records in this distribution

| Material | Where it is | What a check can establish |
| --- | --- | --- |
| Scenario ledger | `cases/cases.jsonl`, `results/survey.json` | The 2,898 case IDs, typed targets, and historical verdicts. `verify_public_c2.py` checks this catalog against its recorded digest. |
| Requirements and targets | `cases/requirements.jsonl`, `cases/targets.jsonl` | The 3,359 requirement IDs and 694 primary targets used by the browser and SQLite build. |
| Public evidence files | `cases/artifacts.jsonl` and `evidence/` | Path, byte count, and SHA-256 for files included here. `query.py --case-evidence` checks the files it lists. |
| Version index | `compatibility/runs.jsonl`, `compatibility/engines.json` | 4,082 rows bound to an identified build. `version_observations.py validate` checks the row identities and recorded digests. |
| Legacy references | [`evidence/legacy226-source-locator-20261118/locator.json`](../../evidence/legacy226-source-locator-20261118/locator.json) | 226 targets and 2,476 references, classified by what this distribution can show. On the saved-evidence check for this tree, 1,750 references were `PUBLIC_INCLUDED` and 726 were `PUBLIC_DERIVED`. |
| Restored historical material | [`evidence/legacy226-restored/`](../../evidence/legacy226-restored/index.html) | 978 additionally selected comparison records, logs, and fixtures, published as HTML. |
| Case comparisons | `evidence/case-condition-comparisons/` | The public C2 check reported 1,158 comparison records and 9,031 distinct files on this tree. |
| Native reference archive | [`vendor/emuera/`](../../vendor/emuera/README.md) | The pinned Emuera1824+v24 archive and its accompanying notices. |

`PUBLIC_INCLUDED` means the distribution contains bytes matching the recorded source, at a relative path or as a named archive member. `PUBLIC_DERIVED` means the distribution contains an excerpt or projection, with a path, case ID, and JSON Pointer back to the selected observation. The [legacy reference section](results.md#legacy-references) defines the remaining classes, including `PRIVATE_RETAINED` and `MISSING_OR_UNVERIFIED`.

## Originals retained outside this distribution

Some source records used to produce the published projections are not in the survey repository.

- The public C2 verifier reports that the original authorization and the full C2 acceptance audit are retained separately. The three v24 boundary decisions included in `cases/c2-boundaries.jsonl` are scope decisions: command bodies or later effects that were not observed remain unobserved. The published report does not include the internal acceptance notes.
- Product regression fixtures referenced by `cases/regression-baseline.zip` belong to the PyEmuera product tree identified by that baseline. This repository records the case IDs, requirement links, and evidence digests used to cite them. It does not contain the product test suite.
- A `PRIVATE_RETAINED` locator entry identifies an original that remains in private custody. The entry does not publish the storage location or the original bytes.
- Engine output and exception text captured during a live harness run can contain local paths. The [harness guide](../../harness/README.md) treats new attempt directories as local records. Publish a capture only after removing those paths, or cite the saved digest instead.

The historical project used engine observations and AI-assisted review. A hash of a retained file does not turn that review into an independent measurement. The [method note](method.md) states the finite scope of the comparison.

## Historical Emuera distributions

The 208 historical Emuera distribution archives are catalogued separately from the survey evidence. Their public inventory is [`preservation/catalog.json`](../../preservation/catalog.json), with the bilingual guide in [`preservation/`](../../preservation/README.md). The archives themselves are distributed in the preservation release package named by that guide, `Emuera-preservation-archives-20261119.zip`. The survey baseline Emuera1824+v24 is upload number 493 in the catalog.
