# Formal PyEmuera regression

## Survey 1.4.0 · PyEmuera 3.6.0

The 4,461 formal tests ran on review-03. The public build includes documentation updates. The [registration](../../../cases/regression-inventories/3.6.0-publication.json) records the release commit and differences. Original observations remain available for review-01 (4,449 tests), review-02 (4,457) and review-03.

- Measured pyz SHA-256 `8b5a60f764d2f1477ca81da5d490c1c20c517621a8964beace4276b5ffff7eb5`
- Public pyz SHA-256 `deb658bf15ba45a7dbfa3cabfda975f8448c986207cee959fc4c0c31c355aee9`
- Public runtime ZIP SHA-256 `b9ee7c7460a22e41a88e20d5dd2fb72ea56e2ec3075b2112d98b9c8c430a5939`

Place the public PyEmuera.pyz and source ZIP next to the extracted Survey folder. Run these commands from the Survey root with a fresh output directory.

```console
python -B tools/release_history.py verify --require-release --check-html
python -B tools/replay_survey.py regression --engine ../PyEmuera.pyz --source-sha256 e6b918dbb89e08858dd7465b626a06f2e526aa059b7532bd8aba3b3db8c9d91c --source-zip ../PyEmuera-3.6.0-source.zip --restore-only --output ../restore-360
```

The Survey and matching zipapp suffice for restoration. Omit `--source-zip` and its argument if you do not have the source ZIP. Providing it also checks all 4,224 restored files against the archive.

## Registered PyEmuera 3.5.0 regression

The separate PyEmuera regression suite covers 4,423 test IDs. We ran it on CPython with platform-specific skips. Windows passed 4,413 and skipped 10. Linux passed 4,393 and skipped 30. Neither run had failures or errors. The new suite keeps all 4,290 regression IDs from 3.2.0 and adds 133. For each of the three builds, all 4,210 restored files matched the corresponding source ZIP. [registered release history](../../../compatibility/release-history.html) and [formal regression receipts](../../../evidence/version-comparison-3.5.0/2e3f3d6af714835d45b919089637f5d019e8588c9d2cae9bb58b03f6d81ae572/receipts.zip)

[日本語](README.ja.md) · [Replay playlists](../../playlists/README.md)

### Restore and verify 3.5.0

Place the distributed `PyEmuera.pyz` (SHA-256 `2dbae3bc07c568dc31d287807c3500aaffe39515c5df5e92e5aea44a518af11c`) and the release asset `PyEmuera-3.5.0-source.zip` beside the Survey directory. Run these commands from the Survey root using a fresh output directory. Omit `--source-zip` and its argument to restore without comparing the source archive.

```console
python -B tools/release_history.py verify --check-html
python -B tools/replay_survey.py regression --engine ../PyEmuera.pyz --source-sha256 53ea4cafeaaddbb6aade4d2fe7af6af8c2bd284b2217e054bb78b2b15b70090a --source-zip ../PyEmuera-3.5.0-source.zip --restore-only --output ../restore-350
```

| Build | pyz SHA-256 |
| --- | --- |
| Formal regression | `e0a5f2a3e62880334901c2ff3f51b90ad8a015161993a309bf3dda7513868bf6` |
| 114 display and input checks | `353945e49de8f8739bc2f00b8bfa9438250f4e2d55498f78353520b104b566d2` |
| Public release after documentation updates | `2dbae3bc07c568dc31d287807c3500aaffe39515c5df5e92e5aea44a518af11c` |

The public release updates the bundled documentation. It inherits the regression and display/input results because the code, specification data and test assets are identical.

To restore either earlier build, supply that pyz, omit both `--source-sha256` and `--source-zip` with their values, and choose a new output directory.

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
