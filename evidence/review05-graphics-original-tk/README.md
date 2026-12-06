# Real Tk replay of 27 archived Native graphics cases

[日本語](README.ja.md)

We replayed 27 graphics and sprite cases using the archived Native ERB and settings, with the original ERB filenames. Real Tk on Windows and on Alpine Linux under Xvfb captured script return values, variables, evaluation order, sampled pixels and stops. The probe placed the test windows offscreen.

- For 25 cases, the observations from build `19383182` matched on both operating systems within the recorded scope.
- The expression and command forms of GSETPEN previously matched the stop location and preceding output, with a different displayed reason. We reran both on build `c4f3a94a` on both operating systems. The two-line unexpected-stop diagnostic now matches as well. The compared builds have separate receipts.
- For OBS230 observations 3 and 4 in GQUERY230, we join only continuations in the recorded order where a logical line wrapped. The raw display rows remain available in the evidence archive. The comparison preserves all values and spaces.
- The terminal replay reached a scoped match for two GCLEAR cases and one GQUERY230 case. The real-Tk observations belong to their GUI conditions, with the remaining terminal cases still unverified.

## Captures and replay

The [observation index](summary.json) and `cases/` identify each case, engine, compared rows and diagnostic, and archive member digests. The [archived comparisons](../graphics-same-input-contract/index.json) identify the original inputs and provenance. The [raw capture ZIP](readbacks.zip) contains Tk display history and JSONL exchanges. The recorded scope excludes natural exit codes from Native.

To replay with `probe_graphics_original_tk.py`, prepare a fixture ZIP containing `index.json` and its ERB and configuration members. The index declares the `engine_sha256` and maps each case in `cases` to the original filename and its `member` and `sha256`. The archived comparisons provide the original filenames, input hashes and storage paths under `files`.

```console
python -B probe_graphics_original_tk.py /path/to/product-source /path/to/PyEmuera.pyz fixture.zip result
```
