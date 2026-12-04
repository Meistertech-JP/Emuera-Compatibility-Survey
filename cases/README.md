# Exploring survey cases

[日本語](README.ja.md)

Use the [version history](../compatibility/case-history.html) to look up a case ID, or the [command reference](../docs/survey-browser.html) to follow a command to its requirements, examples and evidence. Both work offline.

| File | Unit and purpose |
| --- | --- |
| [syntax.jsonl](syntax.jsonl) | One grammar case with inputs, observations by version and evidence |
| [supplemental-items.jsonl](supplemental-items.jsonl) | One supplementary survey item, including items without an execution mode |
| [supplemental-modes.jsonl](supplemental-modes.jsonl) | One execution mode with parent items, inputs and observations by version |
| cases.jsonl | One main scenario with its original verdict, typed targets, input and output references and comparisons |
| requirements.jsonl | One requirement ID and typed target. Recorded aliases resolve through caseLinks. Original wording, translations and roles come from reference/requirements_ja.jsonl |
| targets.jsonl | One primary target keyed by kind and name, with its historical outcome, cases and evidence. The existing reference sources supply descriptions and genres |
| artifacts.jsonl | One stable evidence ID with a public path, SHA-256, role and assignment. Distinct conditions can refer to identical bytes |
| reader-layout.json and reader-projections.jsonl | Presentation records for the existing offline reader, including the 226 legacy targets and supplemental observations |

Input assignments distinguish byte matches, shared inputs and evidence linked to the case. Missing, unreached and scoped observations retain their historical meaning. One scenario also refers to a supplementary _Rename.csv preprocessing condition outside the 694 primary targets.

Keep existing case and artifact IDs stable. Append runs and observations for a new engine version to the same case. Count independent runs only when the evidence supports that interpretation. The [record schema](record.schema.json) describes the JSONL records. Evidence availability and historical verdicts retain their original scopes.

## Registering and regenerating observations

Add a build to [engines.json](../compatibility/engines.json) when its executable SHA-256 is new. Register the evidence files and the case, run, observation and comparison records in [records.jsonl](../compatibility/records.jsonl). The [record fields and validation rules](../compatibility/README.md) describe what each record contains. Keep the evidence under `evidence/` and retain the input bytes used for the run.

Use the repository root for these commands:

```console
python -B tools/update_survey.py --database ../survey.sqlite3
python -B tools/update_survey.py --check
python -B tools/export_regression.py export --output ../survey-regression.zip
```

In a Git checkout with unrelated files, stage new source and evidence files and add `--tracked` to the first two commands to use the Git index as the release inventory. An extracted distribution uses its own file inventory. The database and regression export can be regenerated outside the checkout.

From the repository root, verify the offline reference against the case catalog and editorial sources:

```console
python -B tools/survey_browser/build_survey_browser.py --check
```

To inspect the historical import, select a fresh output directory. The import verifies the original case IDs, verdicts and typed targets. The maintained JSONL files include later evidence and requirement edits, so keep them as the source for the offline reference.

```console
python -B tools/survey_browser/import_review_433e.py ../reimport-check
```

A field reference such as `{"$field":"preview"}` reads the named field from the checked record_path and record_pointer. An artifact preview such as `{"decode":"cp932"}` decodes the verified source bytes using the recorded encoding.

Run `python -X utf8 -B tools/query.py --case-evidence CASE_ID` to read the evidence referenced by the original comparison and the evidence added to the case ledger. The command checks observation files, comparison records, and replay guides against the distribution manifest.

## Querying SQLite

Run the following from the repository root. Use a database location outside the repository.

```console
python -B tools/case_database.py build --db ../survey.sqlite3
python -B tools/case_database.py query GLOBAL03 --db ../survey.sqlite3
python -B tools/case_database.py stats --db ../survey.sqlite3
```

Add `--json` to query for a machine-readable result. Run build again after editing the source data.

[Editing the reference and translation sources](../reference/README.md)
