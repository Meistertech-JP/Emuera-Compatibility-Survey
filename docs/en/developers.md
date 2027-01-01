# Developer guide

[日本語](../ja/developers.md) · [Overview](../../README.md) · [Case records](../../cases/README.md)

## Survey 1.4.0 · PyEmuera 3.6.0

Of 2,898 main scenarios compared with saved observations from Emuera 1.824+v24, all matched within scope on Windows and 2,896 on Alpine Linux, on both CPython and PyPy. We revisited ten previous Linux differences in real Tk windows. Two still depend on Arial. No case remains unresolved within scope. The totals include earlier observations and count none of the 31 targeted rechecks as additional scenarios.

The separate PyEmuera regression suite has 4,461 tests. Windows passed 4,451 and skipped 10. Linux passed 4,431 and skipped 30. Neither run had failures or errors. The public build inherits the measured results because code, specifications and test assets match.

Switch between native comparisons and product tests in the [version history](../../compatibility/release-history.html). [Restore the regression suite](../../harness/fixtures/regression/README.md) · [PyEmuera 3.6.0](https://github.com/Meistertech-JP/PyEmuera/releases/tag/v3.6.0)

```console
python -B tools/case_database.py build --db ../survey.sqlite3
```

```sql
SELECT b.version, json_extract(b.payload, '$.review'), r.platform, r.outcome, count(*)
FROM release_regression r JOIN release_builds b USING (source_sha256)
GROUP BY 1, 2, 3, 4 ORDER BY 1, 2, 3, 4;

SELECT b.version, json_extract(b.payload, '$.review'), m.case_id, json_extract(m.payload, '$.effective.Lcp')
FROM release_main m JOIN release_builds b USING (source_sha256)
WHERE m.case_id = 'DISPLAYLINES202_C202_13' ORDER BY 1, 2;
```

Run the commands from the extracted distribution or from a checkout of the survey. Search and replay use Python 3.10 or later and the standard library. The PyEmuera regression suite requires Python 3.11 or later. Save generated databases and exports outside the survey directory.

Case lookup, SQLite database generation, and regression export were tested on Windows 10 with Python 3.12.10 and on Alpine Linux 3.24 with Python 3.14.10.

Grammar and supplementary records are maintained in JSONL. Register inputs, observations by product version and references to evidence there before generating the HTML and SQLite database. See the [replay playlists](../../harness/playlists/README.md) for full-suite commands.

## Previous results for 3.5.0 and 3.2.0

Against saved Emuera 1.824+v24 observations, all 2,898 main scenarios matched within scope on Windows. Linux had 2,888 matches and 10 environment differences. These counts apply separately to CPython and PyPy. We rechecked 114 display and input scenarios with a pre-release build (pyz `353945e4…`). Other results carry forward from unchanged execution paths. Four Windows held-key cases used replayed key states on an isolated Tk desktop.

The separate PyEmuera regression suite covers 4,423 test IDs. We ran it on CPython with platform-specific skips. Windows passed 4,413 and skipped 10. Linux passed 4,393 and skipped 30. Neither run had failures or errors.

[registered release history](../../compatibility/release-history.html) and [formal regression receipts](../../evidence/version-comparison-3.5.0/2e3f3d6af714835d45b919089637f5d019e8588c9d2cae9bb58b03f6d81ae572/receipts.zip)

The formal PyEmuera 3.2.0 record covers 4,290 IDs keyed by the full zipapp SHA-256. The measured build `72db890058df19c6b98e8571809231c1b1691dc6b86bbe04413088067ead0ea6` recorded 4,279 PASS / 11 SKIP on Windows and 4,263 PASS / 27 SKIP on Linux, with no FAIL or ERROR on either host. The [formal record for the measured build](../../evidence/version-comparison-3.2.0/review06-c28255cc-formal/summary.json) includes skip reasons. Recomparison of saved terminal output and the separate finite observations are summarized in the [results guide](results.md) and [additional observation records](../../evidence/native-v24/main-review06/README.md).

## Look up public builds and measurements

In Survey 1.4.0, query the `release_publications` view for the public and tested builds. Join to the original observations on `evidence_source_sha256`.

```sql
SELECT survey_version, version, product_commit, pyz_sha256, source_sha256,
       measured_pyz_sha256, display_input_pyz_sha256, evidence_source_sha256
FROM release_publications WHERE version IN ('3.5.0', '3.6.0') ORDER BY version;
```

## Look up a target or case

```console
python -B tools/query.py SET
python -B tools/query.py PRINTW01
python -B tools/query.py --case-evidence PRINTW01
python -B tools/query.py structural_syntax:PRINTDATA
```

`query.py` writes UTF-8 JSON to standard output. In Windows PowerShell 5.1, decode a pipeline as UTF-8:

```powershell
$previousEncoding = [Console]::OutputEncoding
try {
    [Console]::OutputEncoding = [System.Text.Encoding]::UTF8
    $json = (python -B tools/query.py expression_function:SUBSTRINGU) -join "`n"
    if ($LASTEXITCODE -ne 0) { throw "query.py failed ($LASTEXITCODE)" }
    $data = $json | ConvertFrom-Json
} finally {
    [Console]::OutputEncoding = $previousEncoding
}
```

Checked results:

| Command | Exit | Result |
| --- | ---: | --- |
| `python -B tools/query.py SET` | 0 | One typed target, `command_or_syntax:SET`, with historical outcome `matched_in_finite_scope`. Linked scenarios: `P30SIZEOOB` and `SETTRACE01_20261114`, both `matched_scoped`. The `cases` array is empty because `SET` matches a target name, not a case ID. |
| `python -B tools/query.py --case-evidence PRINTW01` | 0 | Historical verdict `matched_scoped`. Two case-linked inputs and four outputs, each with a repository-relative path and SHA-256. |
| `python -B tools/query.py structural_syntax:PRINTDATA` | 0 | One typed target and 17 linked scenarios. `--kind` is not required when the kind is included in the query as `kind:NAME`. |

`--kind` filters typed targets and some evidence fields. It does not remove a case-ID match from `cases`. Exit 0 means the lookup completed. Read the target and the count in each field before treating a match as the requested kind. `--partial` changes the exit code when a covered integrity error is skipped. See [How to read the results](results.md) for the exit codes and the supplemental index.

To display one pinned case projection, use the [case reader](../../tools/CASE_READER.md). It needs the register directory and the SHA-256 of that register’s `manifest.json`, obtained from a separate trusted source. Exit 0 means the lookup and its integrity checks finished. It does not mean the case passed.

## Build and query SQLite

The database is derived. The default path is in the operating system’s temporary directory, and a build replaces it atomically.

```console
python -B tools/case_database.py build --db ../survey.sqlite3
python -B tools/case_database.py stats --db ../survey.sqlite3
python -B tools/case_database.py query PRINTW01 --db ../survey.sqlite3
```

A build on this tree reported:

```text
targets: 694 primary, 1 supplementary
requirements: 3359
cases: 3095 (114 grammar, 2898 main, 83 supplemental_mode)
case evidence rows: 282741
runs: 4082 (source: version_observations)
```

`stats` repeats those counts and records the build time. `query PRINTW01 --json` returns the main-scenario row, the typed target, two evidence inputs, four evidence outputs, and two versioned runs. On this tree those runs are PyEmuera 3.0.0 (`8a7b3697b97155c4dc994c8349c6756bb0401000d3bbccd8e85ff046e3774b35`) and PyEmuera 3.1.0.dev1 (`5ab5fcca17232d57b74b7eb5ab227af9a0210aec483c084cf4119f7e9c53bc05`). Add `--json` when another program reads the result. Rebuild after changing the source records.

The 282,741 evidence rows are references from cases to artifact IDs. They are not 282,741 distinct files. The artifact table holds the distinct public paths and digests.

## Export regression assets

```console
python -B tools/export_regression.py export --registered-only
python -B tools/export_regression.py export --output ../survey-regression.zip
```

`--registered-only` reads comparisons in [`compatibility/records.jsonl`](../../compatibility/records.jsonl) whose `regression.expected_observation_id` selects one observation belonging to that comparison. On this tree the file has no records yet, and the command prints:

```json
{"registered": [], "schema": "pyemuera-survey-regression.v1"}
```

The export without `--registered-only` also reads the frozen product baseline in `cases/regression-baseline.zip`. That baseline records the historical 953-case product regression set and its 1,447 import references. Export reads saved data and does not launch an engine.

The [case guide](../../cases/README.md) also describes `verify-provenance`. This check requires the pinned PyEmuera source ZIP used to accept the historical baseline. To pass a newer survey ZIP such as 1.1.0, add `--candidate`. Use `--survey-sha256` and `--survey-commit` with trusted values to pin that ZIP and its source commit. Use `export` for an extraction from the public survey alone.

## Check saved evidence

These commands read the distribution and do not rewrite it.

```console
python -B tools/verify_saved_evidence.py
python -B tools/import_legacy_version_observations.py
python -B tools/version_observations.py validate
python -B tools/build_case_history.py --check
python -B tools/survey_browser/build_survey_browser.py --check
python -B tools/verify_public_c2.py
```

Checked output on this tree:

| Command | Exit | Output |
| --- | ---: | --- |
| `verify_saved_evidence.py` | 0 | 1,780 saved case observations. Reference classes: `PUBLIC_INCLUDED` 1,750, `PUBLIC_DERIVED` 726. The other four classes were 0. Fixture layouts: 172. |
| `import_legacy_version_observations.py` | 0 | `Verified preserved index: 4082 rows across 22 adapters.` |
| `version_observations.py validate` | 0 | JSON object with `"rows": 4082` and one count per collection. |
| `build_case_history.py --check` | 0 | `case-history.html: matches (33,510,393 bytes)` |
| `build_survey_browser.py --check` | 0 | `survey-browser.html: 63,736,715 bytes` |

This command checks the original 2,898 scenarios, 1,158 comparison records and three documented execution boundaries in Native v24. It verifies public IDs, observations, scopes and expectations without launching an engine. Internal approval records are outside the distribution.

`python -B tools/update_survey.py --check` verifies the generated HTML and the public file manifest together. Run it when regenerating a distribution. In a Git checkout that contains files outside the release set, add `--tracked` so the manifest uses the Git index. Do not point `--database` inside the survey tree.

## PyEmuera 3.6.0 candidate 2 (review-02)

The SHA-256 of the product source ZIP identifies each candidate. The formal suite has 4,457 IDs, including eight new tests in `test_tk_image_scheduling`. Both operating systems used the same pyz, source ZIP and product commit as the distribution. Public receipts retain the import path from `PyEmuera.pyz` onwards and the module digest, omitting the local directory.

The 2,898 main results come from review-01. The original `main.jsonl` and measured engine identity are linked through `inheritance.json`. For review-02 we checked 31 conditions against saved Emuera observations on Linux PyPy (29 in Tk windows and two on the CLI). See `recheck.json` in the [supplementary evidence](../../evidence/version-comparison-3.6.0/a836aec2b087254f3fe266081b395310a11b2e3c87c52ee0d570393e27412ca6/receipts.zip). Performance measurements do not determine compatibility.

The keys `release_builds.source_sha256` and `release_regression(source_sha256, platform, test_id)` keep earlier records distinct. Run `python -B tools/release_history.py verify --check-html` to check the original evidence, formal results and generated history page.

## Register an observation

New runs, observations, and comparisons go in [`compatibility/records.jsonl`](../../compatibility/records.jsonl), one JSON object per line. Evidence files go under `evidence/`. [`compatibility/README.md`](../../compatibility/README.md) is the field reference. The record kinds are `artifact`, `case`, `run`, `observation`, `comparison`, and `scope_correction`.

1. Add the executable to [`compatibility/engines.json`](../../compatibility/engines.json) when its SHA-256 is not already listed. The engine name groups a family. The SHA-256 distinguishes the build.
2. Register each evidence file as an `artifact` with its path, byte count, lowercase SHA-256, role, condition ID, and provenance.
3. Register a `case` when the condition or its purpose is new. A repeat of an existing condition keeps the existing case ID.
4. Register the `run`. Use `archive_row` with the `row_id` from [`compatibility/runs.jsonl`](../../compatibility/runs.jsonl) for a saved run, and an empty `execution` object. Use `repeat_of` with the same row ID, plus the new `execution`, for a new run of that saved condition. Fixture paths and digests must match the saved row.
5. Register one `observation` per channel. The value is derived from the captured bytes. The default is the whole UTF-8 capture. A selector can name an encoding, a one-based line, or a JSON Pointer.
6. Register a `comparison` with two observation IDs, the rule `exact`, and a bilingual scope. Set `regression.expected_observation_id` only when that observation should be exported as the expected regression result.
7. For a wording correction, register a `scope_correction`. `previous_sha256` is the SHA-256 of the previous `{"en","ja"}` object encoded as UTF-8 JSON with sorted keys, no extra whitespace, and unescaped non-ASCII characters.

Then regenerate and check:

```console
python -B tools/update_survey.py --database ../survey.sqlite3
python -B tools/update_survey.py --check
python -B tools/export_regression.py export --registered-only --output ../survey-regression.zip
```

[`tools/import_legacy_version_observations.py`](../../tools/import_legacy_version_observations.py) is the migration check for the preserved 4,082-row index. It verifies the historical adapters and the documented differences from later evidence indexes. Use [`records.jsonl`](../../compatibility/records.jsonl) for observations you add.

## Replay compatibility against Native Emuera

The main, grammar and supplemental replay defaults resolve observations from `cases/native-expectations/*.jsonl`. A case condition can reference a Native log line and its SHA-256 or identify missing evidence. The engine adapter supplies comparable observations. The case's `native_compatibility` field contains the Native comparison details. The summary's `platform_results_basis` identifies what the `platforms` field measures. [Replay commands and rules](../../harness/playlists/README.md)

## Regenerate the HTML

```console
python -B tools/build_case_history.py
python -B tools/survey_browser/build_survey_browser.py
python -B tools/update_survey.py --check
```

The builders rewrite `compatibility/case-history.html` and `docs/survey-browser.html` from the checked-in records. `--check` compares a fresh render with the file on disk. `build_case_history.py --verify-hashes` checks the SHA-256 and byte counts of evidence referenced by the versioned run index.

## PyEmuera 3.6.0 candidate 3 (review-03)

Select the 3.6.0 public build in the [release history](../../compatibility/release-history.html) and check its review-03 measurement to inspect the 4,461 formal test results by operating system. All 4,457 earlier outcomes and skip reasons were preserved. Four new tests cover display patch transmission. Both systems ran the review-03 zipapp. The public build differs in documentation and compression.

The 2,898 main scenario results retain their original attribution to candidate 1. We separately checked 31 conditions on candidate 3 against recorded Emuera output using Linux PyPy (29 in Tk windows and two on the CLI). See `recheck.json` in the [evidence ZIP](../../evidence/version-comparison-3.6.0/c8dbcfa69133336b09c0f40d69a4c39a384fc8d90a46615e310d79df39fe1bcc/receipts.zip). The additional product tests do not increase the main scenario count.
