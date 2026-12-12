# Observations by version

[日本語](README.ja.md) · [Open case history](case-history.html)

[TWAITZERO01 measurements and native controls](../evidence/twaitzero01-350/README.md). Ordinary Enter does not release a zero-duration wait with flag 1. The 3.2.0 release and 3.5.0 candidate matched in four environments.

[Results against Native Emuera and their scope](../docs/en/results.md) · [Archived comparison between PyEmuera 3.1.0 and a 3.2.0 development build](../evidence/version-comparison-3.2.0/README.md)

Search by case ID, verdict or target name. A case shows its saved conditions, scoped observations, stop positions and links to evidence for Native Emuera, the public PyEmuera release and identified development candidates. Evidence links lead to the full text of longer excerpts.

`runs.jsonl` indexes records that identify an engine in the included comparison material. Rows carry a case ID, collection, engine identity and available SHA-256, scope, paths and JSON Pointers. The index distinguishes saved runs, archived observations, projections and VM replays. Several rows can derive from one execution. Other evidence remains available through the original case links.

`engines.json` owns the list of identified builds. `records.jsonl` owns newly registered runs, observations and comparisons. A new condition can be registered as a new case. Repeat executions of a case share the same case ID.

| Record kind | Fields in addition to `kind` and `id` |
| --- | --- |
| `artifact` | `path` under `evidence/`, `bytes`, lowercase `sha256`, `role`, `condition_id`, `provenance` |
| `case` | `targets` as kind/name pairs, `requirement_ids`, `condition_id`, bilingual `purpose`, `expected_channels`; optional `related_case_id` or `related_case_ids` |
| `run` | `case_id`, `engine_sha256`, `condition_id`, artifact IDs in `fixture` and `evidence`, `execution` with environment, outcome and record_id. Use `archive_row` for a saved run, or `repeat_of` for a new run using the saved condition. |
| `observation` | `run_id`, `channel`, `status`, run evidence IDs and bilingual `scope`; optional selector and bilingual `correction` |
| `comparison` | Two `observations`, `requirement_ids`, `rule` (`exact`), bilingual `scope`; optional `regression.expected_observation_id` |
| `scope_correction` | Historical `case_id`, `previous_sha256`, and bilingual `scope` and `reason` |

A bilingual object has `ja` and `en` string fields. Channels include stdout, stderr, display_history, html_readback, outputlog, state, debugger, gui, pixels, input_wait, diagnostic and save_file. The validator derives the value from the capture tagged with that channel. By default it decodes the complete UTF-8 capture. A selector can specify an `encoding`, a one-based `line`, or a JSON `pointer` for typed values. Spaces and newline sequences are preserved. Fields `value` and `verdict`, when supplied, are assertions checked against the evidence and the comparison rule. An `unobserved` or `unreachable` observation has a null value and yields an `insufficient` comparison.

Use `related_case_ids` when one condition contains observations for multiple historical scenarios. Each engine execution has a single run record. Individual observations can select different values from that run's capture. The historical scenario links are searchable in the case browser, case-evidence CLI and SQLite index.

Use the `row_id` of a saved entry in runs.jsonl for `archive_row` and supply an empty `execution` object. A new run for that historical condition supplies its own execution and uses the same row ID in `repeat_of`. Fixture paths and digests must match the saved row. The archived side references the original capture and selects its value. For a case-level check without an established requirement link, use an empty `requirement_ids` list. A regression export requires the condition to support a specific requirement.

For a correction to an older case scope, `previous_sha256` hashes the UTF-8 encoding of the prior `{"en":...,"ja":...}` object with sorted keys, no JSON separator whitespace and unescaped Unicode. The correction records the replacement wording and its reason alongside the original evidence.

The historical run index and collection indexes remain available for citation. Replaying the legacy adapters is a separate check. It verifies all 4,082 record identities, and the 14 documented differences from newer evidence indexes are checked by digest.

```console
python -B tools/import_legacy_version_observations.py
python -B tools/version_observations.py validate
python -B tools/build_case_history.py
python -B tools/build_case_history.py --check
```

See [registration and regeneration](../cases/README.md) for the normal update command.

Saved GUI follow-ups are indexed from `gui-followups.json`. The PARCOV01 entry links the before and after crops, original ERB and configuration through the existing evidence index. Its observation ends at the continuation marker after Enter.

The LOADGLOBAL truncation case includes the original Native and PyEmuera 3.0.0 observations, plus CLI replays with c038 and the frozen f034 candidate. The JSON and Emuera-text rows identify the specific truncated inputs and raw streams. The saved Native run reached the continuation marker and has no observed natural exit.
