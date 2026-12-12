# Formal PyEmuera regression

## Registered PyEmuera 3.5.0 regression

The separate PyEmuera regression suite has 4,423 tests. Windows passed 4,413 and skipped 10. Linux passed 4,393 and skipped 30. Neither run had failures or errors. The new suite keeps all 4,290 regression IDs from 3.2.0 and adds 133. Registered asset restoration matched all 4,210 measurement-side files and 4,210 distribution-side files. [registered release history](../../../compatibility/release-history.html) and [formal regression receipts](../../../evidence/version-comparison-3.5.0/2e3f3d6af714835d45b919089637f5d019e8588c9d2cae9bb58b03f6d81ae572/receipts.zip)

[日本語](README.ja.md) · [Replay playlists](../../playlists/README.md)

### Restore and verify 3.5.0

Place the distributed `PyEmuera.pyz` (SHA-256 `353945e49de8f8739bc2f00b8bfa9438250f4e2d55498f78353520b104b566d2`) and source ZIP beside the Survey directory. Run these commands from the Survey root using a fresh output directory. Omit `--source-zip` and its argument to restore without comparing the source archive.

```console
python -B tools/release_history.py verify --require-release --check-html
python -B tools/replay_survey.py regression --engine ../PyEmuera.pyz --source-sha256 2e3f3d6af714835d45b919089637f5d019e8588c9d2cae9bb58b03f6d81ae572 --source-zip ../PyEmuera-3.5.0-source.zip --restore-only --output ../restore-350
```

## 3.2.0 records and earlier procedure

The formal regression suite tests PyEmuera-specific product behavior. Its inventory is selected by the full SHA-256 of the PyEmuera zipapp; matching only the version string is not sufficient because several builds can share a version number. The measured 3.2.0 zipapp is `72db890058df19c6b98e8571809231c1b1691dc6b86bbe04413088067ead0ea6` and has 4,290 IDs. See the [inventory index](../../../cases/regression-inventories/index.json).

The distributed zipapp has SHA-256 `091f916d89ed7ba1d401739bf7c0fee962a1a17103fcac8c8f9c2f42a24018f0` and its source ZIP has SHA-256 `f2a688f6759d31860503341410b20798c2e2a62df2cfa52d3e7a6f31ec13a276`. Documentation changes account for the new digests. The 4,290 test IDs, executable code, specifications and test inputs match the measured build. Append `--restore-only` to the command below to restore the files without running tests.

From the Survey root, use Python 3.11 or later, the registered zipapp, and a new output directory:

```console
python -B tools/replay_survey.py regression --engine ../engines/PyEmuera.pyz --output ../formal-run
```

To inspect the saved formal result without running the engine, use `python -B tools/replay_survey.py regression --mode evidence`. Add `--case TEST_ID` to select one ID. The [formal record for the measured build](../../../evidence/version-comparison-3.2.0/review06-c28255cc-formal/summary.json) reports Windows 4,279 PASS / 11 SKIP and Linux 4,263 PASS / 27 SKIP, with zero FAIL and ERROR on both. SKIP means the test was not run under the host's available facilities; it is not a pass. Individual skip reasons are in the record.

The runner restores the registered source and fixture files into the output directory, verifies their bytes, then invokes the matching product test runner with the release suite. `cases.jsonl` contains one outcome per test ID; `summary.json` identifies the build, counts, and skip reasons; `official.json` and `official.log` preserve the product runner's output. Some tests need Tk or a local HTTP fixture. A fresh comparison can use `--baseline` with another registered zipapp. Never reuse an existing output directory.

Older releases and development builds remain in the inventory with their own IDs and fixtures. Compare reports only after matching the full zipapp SHA-256 and, where applicable, the registered source ZIP digest. The [replay guide](../../playlists/README.md) explains the other playlists and modes.

The original product notices and licenses are preserved with the fixtures.

## Restoring and registering builds

The runner combines the [layout](layout.json), [shared objects](objects.zip), [regression inputs](../../../cases/regression-baseline.zip), supplied zipapp and build-specific delta. [Earlier notices](notices/3.1.0/) remain available. See LICENSE and THIRD_PARTY_NOTICES.md in the restored source for that build.

Register a build using both digests. If only the source changes for an existing zipapp, pass the previous source SHA-256 to `--supersedes`. Earlier entries remain in `previous_sources` and can be selected at replay time with `--source-sha256`.

```console
python -B harness/fixtures/regression/add_candidate.py ../engines/PyEmuera-3.2.0-source.zip --source-sha256 SOURCE_SHA256 --pyz-sha256 PYZ_SHA256
```
