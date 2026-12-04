# Formal PyEmuera regression tests

[日本語](README.ja.md) · [All playlists](../../playlists/README.md)

From the Survey root, use Python 3.11 or later, a registered PyEmuera zipapp and a new output directory.

```console
python -B tools/replay_survey.py regression --engine ../engines/PyEmuera.pyz --output ../formal-run
```

The [inventory](../../../cases/regression-inventories/index.json) is keyed by the full SHA-256 of the zipapp. Each entry gives the ID count and the path and digest of its ID list. That list records the original product source ZIP digest, runner digest and test-scope digests. Several builds can have the same PyEmuera version. Match the full zipapp digest before comparing two reports.

The 3.1.0 release has 3,925 IDs. The earlier 3.2.0 click-input candidate (`2e06e83a…`) has 4,071 and the previous candidate (`2747acdd…`) and the current distribution (`5206bbd7…`) each have 4,098. Each build excludes the 22 characterization-only IDs from its release suite.

The runner restores the registered source files under the output directory and checks their bytes. It then invokes the matching product runner with `--suite release`. See `cases.jsonl` for observed outcomes by test ID, `summary.json` for the build and counts, and `official.json` for the original runner report. Some tests use Tk or a local HTTP fixture. The runner records the reason for each skip. Use `--baseline` to run a second registered zipapp when a fresh comparison is needed.

The 3.1.0 release and earlier 3.2.0 click-input candidate share the original [layout](layout.json) and [objects](objects.zip). An additional candidate can reuse the same Survey objects and use its own zipapp and supplemental fixture ZIP for the other source files. The scripts and bundled source assets retain their [product notices](notices/3.1.0/THIRD_PARTY_NOTICES.md) and [license](notices/3.1.0/LICENSE).

For a new fixed 3.2.0 product build, run the following maintenance command with the exact source ZIP and both SHA-256 values. The IDs come from the release scope and additions contained in that ZIP.

```console
python -B harness/fixtures/regression/add_candidate.py ../engines/PyEmuera-3.2.0-source.zip --source-sha256 SOURCE_SHA256 --pyz-sha256 PYZ_SHA256
```

To register a GUI correction with the same zipapp, pass the current source ZIP SHA-256 to `--supersedes`. A normal `regression --engine` restores the corrected source. The index retains the original inventory and fixtures in `previous_sources`, keyed by the source SHA used for the full run. Add `--restore-only` to inspect the assembled files before running tests.

With the previous zipapp `2747acdd…`, to select the source used for its initial full run, add `--source-sha256 3fe1b9b9ceb0ff0ff2b7a144d5551583afd4706e8e41bef7b9a4210907e5b9b9`.
