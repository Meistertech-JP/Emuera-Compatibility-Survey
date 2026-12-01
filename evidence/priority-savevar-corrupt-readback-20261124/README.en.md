# Bilingual evidence views for priority save cases

[日本語](README.ja.md) · [Offline HTML](index.html) · [Integration notes](INTEGRATION.md)

This standalone package presents the survey case-map's 11 SAVEVAR cases and three `corrupt_save` cases through four views: input, Emuera Native, PyEmuera 3.0.0, and comparison. The HTML works offline and supports filtering by case ID and group. Evidence files use case-specific relative links.

Input fixtures, saves, Native logs, and PyEmuera 3.0.0 stdout/stderr are included byte-for-byte and checked by size and SHA-256. HTML log previews normalize line endings to LF for display, while attached files retain their original bytes. Three SAVEVAR Analysis logs contain private absolute paths, so the package includes normalized summaries with the original log SHA-256 values. Those summaries are derived views, not copies of the original output bytes.

In the ten SAVEVAR parser cases, Native records argument-specific diagnostics while PyEmuera 3.0.0 stops earlier with `E_SOURCE_UNIMPLEMENTED`. These records do not establish how 3.0.0 parses each individual argument, whether SAVEVAR persisted data, or later execution behavior. The eleventh case is static Analysis output, not a runtime comparison. LOADGLOBAL corruption is applied independently to Native `global.sav` and PyEmuera `global.json`. The cases do not use identical corrupted bytes. LOADCHARA includes five conditions. Native natural exit in the corrupt-type condition was not observed, and the runner terminated its owned process during cleanup.

Rebuild and validate from the repository root.

```powershell
python -B evidence/priority-savevar-corrupt-readback-20261124/build.py
python -I -B evidence/priority-savevar-corrupt-readback-20261124/validate.py
python -I -B evidence/priority-savevar-corrupt-readback-20261124/test_caseviews.py
```

Validation checks case IDs and survey pointers, attachment byte counts and SHA-256 values, SAVEVAR input/log mapping, corrupt-save size/value/single-byte changes, generated HTML and manifest, and the absence of private paths. It does not rerun either engine.

See the [original Emuera license](licenses/Emuera1824-v24-license-original.txt), [PyEmuera license](licenses/PyEmuera-3.0.0-LICENSE.txt), and [third-party notices](licenses/PyEmuera-3.0.0-THIRD-PARTY-NOTICES.md). The evidence was selected from local records designated rights-approved by the user. Engine notices do not independently expand rights to each fixture or derived log.
