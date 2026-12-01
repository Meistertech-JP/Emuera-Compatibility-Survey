# Array references and ColorMatrix compatibility findings

[日本語](README.ja.md) · [Survey page](index.html) · [Observation data](observations.json)

Investigation date: 2026-12-01 (revision 2). This record summarizes reproduced defects and comparisons. It contains no PyEmuera runtime fix.

## Summary

The scope comprises one ordinary array-reference finding (PYE-REF-01) and five ColorMatrix findings (PYE-CM-01 through PYE-CM-05). Missing indices in ordinary array references reproduce in all three unmodified PyEmuera 3.1.0.dev1 distributions tested. They accept a two-dimensional scalar read that native Emuera rejects and return `77`. This behavior is therefore not limited to the GUI extension.

The five ColorMatrix symptoms were observed in a GUI experimental build. Most rendering probes in the unmodified builds do not reach the behavior under test because the graphics host is unavailable; those outcomes are inconclusive, not passes or reproduced defects. For an uncreated destination, V1 and V2 return the native source-derived expected value `0`, so the experiment's premature matrix evaluation (PYE-CM-05) does not reproduce. V0 stops at an unsupported operation and is inconclusive for that case.

## Six findings

| ID | Behavior tested | Native behavior / expected result | Unmodified development builds | GUI experimental build |
|---|---|---|---|---|
| PYE-REF-01 | Read a 2D ordinary array as a scalar with no index or only one index | Reject the incomplete reference; return no value and report an error | Reproduced in all 3 distributions: prints `77` and a completion marker, then exits successfully | Same defect reproduced |
| PYE-CM-01 | Missing indices in a 2D/3D ColorMatrix reference | Require the indices required by ordinary array-reference rules | Rendering not reached; inconclusive | Accepts incomplete references and draws |
| PYE-CM-02 | Row and column origin in a matrix reference | Read from the requested origin and retain the 2D/3D matrix offsets | Rendering not reached; inconclusive | Ignores row and column origins; for 3D only the plane index is used |
| PYE-CM-03 | Whether the full 5×5 window fits from the requested origin | Validate the entire window and reject out-of-bounds references | Rendering not reached; inconclusive | Does not reject a window that extends past the array; reads from the origin and succeeds |
| PYE-CM-04 | Character index in a 2D CHARADATA array | Use the character in `MAT:character:row:column` | Rendering not reached; inconclusive | Ignores the explicit character index and uses TARGET |
| PYE-CM-05 | Check order when the drawing destination does not exist | Check the destination first; GDRAWG returns `0`, and the following GGETCOLOR returns `-1` | V1 and V2 match the expected values; symptom not reproduced. V0 stops at an unsupported operation and is inconclusive | Evaluates the matrix first and stops with `E_REFERENCE` |

These ColorMatrix IDs separate observed contract violations. Several findings share reference-processing logic; they do not imply six independent root causes. The GUI experimental probes exercise GDRAWG. GDRAWSPRITE was not run.

## Run counts and evidence limits

Revision 2 ran the original 13 fixtures and two positive controls against each of three unmodified development distributions (15 cases × 3 builds = **45 runs**). The distributed PYZ files were executed directly. Evidence records matching pre/post runtime hashes, input hashes, stdout, stderr, exit status, structured errors, and session reports. No GUI extension was injected and no runtime was modified.

The GUI experimental build has **13 runs** retained from revision 1. These are kept separate from the 45 revision 2 runs because they use a different runtime and conditions. The native execution log in the report records rejection of a ColorMatrix reference with missing indices. Native expectations for the additional cases are derived from fixed Emuera1824+v24 C# source; they are not new native-machine executions. Read “expected result” in the table with that distinction in mind.

## Corrected candidate

On Windows, candidate `ad38872c93fceb5461c29a8f17c7617cff48bc35725966bda20dd2f0da5fe081` ran all 15 fixtures. It rejected the bare 2D scalar read with `E_REFERENCE` and the partially indexed read with `E_INDEX`, both at line 5. The fully indexed control returned 77 and the whole-array VARSET control returned 31. With uncreated images the draw returned 0 and the color query returned −1. Of the ten cases with a created destination, two stopped with `E_INDEX` for incomplete indices and eight with `E_UNSUPPORTED` because a graphics host was required. Pixel results remain unobserved for these ten cases.

## Derivation and scope

Distribution notes and third-party notices identify the GUI experimental build's immediate base as the ERINA build. Of 116 Python modules common to both, 113 are byte-identical; the differing modules and the modules added by the experiment are documented. Reversing ERINA's supplied patches produced a candidate tree that does not exactly match any of the three unmodified distribution archives. The historically exact unmodified archive used to create the experiment, and an archive-wide source Git commit, are not established. No particular unmodified build is claimed as the experiment's historical original.

The implicated ordinary-reference functions do match across the three unmodified distributions and the derivative builds, and the ordinary missing-index behavior reproduces directly in all three unmodified distributions. This supports the finding that PYE-REF-01 is not confined to the derivative GUI feature. These results do not establish behavior in the public PyEmuera 3.0.0 CLI release or in untested versions.

## Replay

See [index.html](index.html) and [observations.json](observations.json) for the survey page and machine-readable observations. Replay into a new output directory with:

```sh
python replay.py <pyz> <new-output-dir>
```

`<pyz>` is the runtime to inspect; `<new-output-dir>` must be a new output directory. A completed replay or a stored observation does not mean compatibility passed. Check each case's expected value, observed value, classification, and whether it was blocked before reaching the relevant behavior.

Windows replay receipts for the [corrected candidate](candidate-replay.json) and [V2](v2-replay.json) record the process exit code, completion marker, values, and diagnostic with the source line for each of the 15 fixtures.

## Additional measurements on Native Emuera

On Windows, Emuera1824+v24 ran the same 15 inputs. Eight printed their values and reached the completion marker. Seven stopped at an array reference. Reading the pixel yielded red (0xFFFF0000) at the 2D matrix origin and blue (0xFF0000FF) at the offset. The explicitly selected character also yielded blue. Uncreated images returned 0 and −1. The scalar and whole-array controls returned 77 and 31. The logs identify the source line, expression and diagnostic for six incomplete references and one out-of-bounds 5×5 window. [Native receipts](native/readback.json) · [Full logs by case](index.html)

A separate startup function calls the original probe. OUTPUTLOG immediately before QUIT captures successful output. The tested expressions, their line numbers, configuration and CSV files are preserved. Each run used the shared lock and an isolated desktop. The harness terminated its own process after collecting the log. Natural exit was outside the observation scope. From this directory on Windows, run:

```text
python -B replay_native.py <existing-shared-lock-directory> <new-output-directory>
```

## Source archive and license

Source archive: `PyEmuera-Compatibility-Bugs-20261201.zip`
SHA-256: `1ad6ec9e7ef0b637d962d2c39918ca639b2c87426458138663f926f6efa999c6`

License: MIT. Copyright (c) 2026 Meistertech-JP.
