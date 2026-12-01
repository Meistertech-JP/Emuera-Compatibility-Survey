# Portable evidence review for priority 182

The [public index](index.json) links each case in the fixed 182-case set to its original survey verdict, the 486-case recovery projection, saved observations, and available public files. The [scope list](priority-182-scope.json) records the semantic recheck scope, side-specific output matches, and hashes. Open the [HTML index](index.html) for offline browsing.

## Verdicts and evidence links

`case_map.scenario_verdict` preserves the finite-scope verdict recorded in `results/survey.json` and the public case map. `audited` records a prior semantic review. Each case's `original_output_matches` lists public files whose SHA-256 matches a saved output. The `archive_attributed_file_ids` subset identifies files whose recovery records link them to the case, engine, and output group. Open “SHA-matched references” in HTML to verify file content. For attribution to a run, consult the case-level comparison or archive record.

The original-output recovery collection contains 189 files. Of these, 167 are engine logs, stdout, or stderr, and 22 are `COMPARISON.json` or `OBSERVATIONS.json` supporting records. The latter are linked per case under `supporting_readback_files` with their registered sides. They are not counted as engine-specific output. Current exact-byte output evidence is available for 145 cases on both sides and 6 on one side. The remaining 31 have no byte-identical output in this index. There are 5,755 exact-byte associations across 714 files. Eleven logs for five cases remain available as path-redacted diagnostics under `path_redacted_outputs`. Two supporting JSON records also have local path values redacted. The original and published SHA-256 values are recorded separately for all 13 files. Two case/file associations point to the same exact output on both sides.

The 10 event-declaration cases also include a separate set of 100 readback records. For each case, the index links the ERB fixture and configuration, two Emuera run logs, and the PyEmuera stdout and stderr, identifying engine side and run. Follow these links in the `event_declaration_records` field or the corresponding HTML column. These 100 records are separate from the 714-file exact-byte output coverage above.

For the five function-declaration cases with a PyEmuera diagnostic stop, follow the PyEmuera output column in the HTML index or `function_declaration_streams` in the JSON index to the ten original stdout and stderr files already recorded in the case map. Each link identifies its case, stream, and SHA-256. The 145/6/31 split and 714 exact-byte files above refer to the original scope list.

An exact case-ID join found all 20 grouped array cases already present in the fixed 182-case set and already included in the historical 146 cases with output on both sides. The recovery adds evidence to those same cases rather than adding case IDs. Each case's `recovered_array_readback` links its input fixture, Native log, and PyEmuera stdout/stderr. `array_recovery_provenance.json` records the read-only archive SHA-256, each exact 7z member name and hash, and the 80 bundled files. The fixture SHA was unchanged across both engines' before/after input checks. PyEmuera reported `E_ARGUMENT` for 8 empty-range cases and `E_INDEX` for 12 reversed-range cases. Native logs recorded `VALUE=0` in 4 cases, `VALUE=2` in 8, and `VALUE=8` in 8.

The supplemental records are indexed under `current_public_availability.recovered_array_readback` and per-case `recovered_array_readback`. They remain separate from the current exact-byte counts of 145/6/31, 5,755 associations, and 714 files. They recover retained runs and do not represent new executions.

Other public evidence includes saved-observation pointers for 115 cases, nonempty excerpts for 75, and 86 case-map reviewed-file references across 25 cases. These channels together provide at least one current public evidence path for all 182 cases. This combined availability is separate from exact output coverage on both sides.

## Limits

The portable package does not contain the full semantic recheck report for all 182 cases. It provides the recheck scope and status, original verdict, hash-verifiable outputs, and supporting readback records. Case-specific values and reasons can be confirmed only where the included output or supporting record states them. Treat unstated reasons as unknown.

Rows from the 486-case recovery collection are source-register projections, not original evidence. Index links use relative paths within the package, and private reports are not linked. Recovered JSON and execution logs preserve their original contents and may contain recorded working-directory paths. Those strings are part of the evidence and are not needed to open the packaged files. An exact-byte match or saved excerpt is not a fresh execution of the historical case and does not prove full engine compatibility. Read each case within its recorded scope and the limits stated by its included evidence.

## Rebuild and verify

Run these commands from the repository root.

```powershell
python -B evidence/priority-182-readback-20261120/build_index.py
python -I -B evidence/priority-182-readback-20261120/verify.py
python -B -m unittest discover -s tests -p "test_priority_182_public_index.py" -v
python -I -B tools/file_set_manifest.py verify `
  --manifest evidence/priority-182-readback-20261120/manifest.json `
  --root bundle=evidence/priority-182-readback-20261120
python -I -B tools/file_set_manifest.py verify `
  --manifest manifests/public-file-set.json --root repo=.
```


## Replay five function declaration cases

On Windows with Python 3.12.10, replay the five `FUNCTION` and `FUNCTIONS` cases using the bundled original inputs. Public 3.0.0 checks archived stdout, stderr and the exit code. Development candidates 886f and 1c0c compare Native values, continuation, and the two diagnostic stops at OUTPUTLOG inside a function.

Add `--case FUNCTION_METHOD_UNSAFE_OUTPUTLOG` to run a single case.

~~~text
python -I -B evidence/priority-182-readback-20261120/replay_function_declaration.py SURVEY.zip PYEMUERA.pyz NEW-RECEIPT.zip --survey-sha256 SURVEY_SHA256
~~~