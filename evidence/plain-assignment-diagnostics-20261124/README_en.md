# Public evidence for five PLAINASSIGN registrations

## Scope and result

This package covers PLAINASSIGN_NUM, PLAINASSIGN_STR, PLAINASSIGN_ALIAS, PLAINASSIGN_TOKENNUM, and PLAINASSIGN_TOKENSTR. These are five registry entries tied to one shared PLAINASSIGN01 fixture and comparison ticket, rather than five independent experiments. Native Emuera was run twice under the same conditions; public PyEmuera 3.0.0 was run once.

Across all seven observation lines, the RHS helper and the indexed LHS helper each ran once, with ORDER=21. This records RHS-first, indexed-target-second evaluation. Every line recorded COUNT=2 and reached DONE; adjacent numeric 99 and string OTHER remained unchanged. Numeric assignment rows recorded 6, while string rows recorded WORD or the empty string. The three engine emuera.log files match byte-for-byte, including their UTF-16 BOMs.

cases.json maps each registry target to its relevant marker rows. PLAINASSIGN_TOKENNUM and PLAINASSIGN_TOKENSTR show token use in assignment positions in this fixture. General use as a binary expression operator is outside the evidence.

## Diagnostics and limits

PyEmuera verified.stderr.bin is preserved as raw bytes without a BOM. ASCII identifiers in the byte stream show two warning records for == at ERB lines 16 and 40, plus a separate OUTPUTLOG warning record. The BOM-less stderr was not decoded as UTF-16. Native GUI warning text was not captured, so the evidence does not establish that Native emitted no warning or that warning displays matched.

The Native runner recorded the process still running after five seconds and then recorded runner cleanup termination. Natural exit and an exit code were not observed. The public PyEmuera run recorded return code 0 and an unchanged pyz hash before and after execution.

The case record says the CSV input was empty, but no independent CSV-directory inventory was preserved. Other untested boundaries are listed in cases.json and verification.json. The existing reader excerpt index had no excerpts for these five IDs; the 33 original files referenced by case-evidence were recovered from the frozen 7z and each matched by SHA-256 and size.

## Files

- cases.json: five registrations, seven observations, the input fixture, observed output, and Japanese/English summaries.
- verification.json: frozen-original checks, hashes and sizes for all 33 source files, the public asset manifest, and evidence gaps.
- inputs/: original ERB fixture and emuera.config.
- comparison/: original COMPARISON.json, conditions.json, and Japanese case review.
- logs/: three raw engine logs, raw public stdout/stderr, and the saved OUTPUTLOG result.

Runner records containing machine-specific absolute paths or PIDs, executable binaries, and runner scripts were not copied into the public bundle. Their original relative paths and SHA-256 values, plus the necessary sanitized run state, are recorded in verification.json. Attached logs remain byte-for-byte raw.
