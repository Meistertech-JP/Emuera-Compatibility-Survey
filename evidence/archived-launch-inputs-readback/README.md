# Replay the release using archived inputs

This record covers 23 MATHINVOKE, METHODNUMORDER and SPRITEABSENT cases. Fourteen cases belong to two shared batches, and nine have individual runs. [Japanese instructions](README.ja.md)

The [index](index.json) links the saved Native output, observation scope, invocation records, inputs and outputs. The historical release invocation did not record input hashes. The follow-up launched released PyEmuera 3.0.0 with the ERB fixture and configuration linked by the Native record and reproduced the archived standard output, standard error and exit status.

Extract the survey ZIP, then run this from its root with Python 3.10 or newer.

```text
python -B evidence/archived-launch-inputs-readback/verify.py
```

To replay the release, run the command on Windows with `--pyz`. Omit `--case` to run all 11 batches. [PyEmuera 3.0.0 release](https://github.com/Meistertech-JP/PyEmuera/releases/tag/v3.0.0)

```text
python -B evidence/archived-launch-inputs-readback/verify.py --pyz path/to/PyEmuera-3.0.0.pyz --case METHODNUMORDER_ABS
```

The verifier checks the saved Native evidence. The fresh runs launch released PyEmuera 3.0.0.
