# Native comparison for all 83 supplemental modes

The same PyEmuera 3.2.0 candidate ran on Windows 10 with CPython 3.12.10 and Alpine Linux with CPython 3.14.10. All 83 modes matched the preserved Emuera 1.824+v24 observations within their case-specific scope on both systems.

The checks include normal preprocessing, macro and label behavior, and load rejection. They preserve line order and spaces in saved transcripts. Unexpected-runtime checks compare the stop type, location, and exception. CLR stack frames, natural termination of the Native process, and host log-file creation are outside the corresponding observation scopes.

The [replay index](replays.json) identifies the engine, execution conditions, and receipt fingerprints. Review the individual [Windows](windows-cases.jsonl) and [Linux](linux-cases.jsonl) results or consult the [earlier logical-line replay](../supplemental-logical-reader-review05/README.md).

```console
python -B tools/replay_survey.py supplemental --engine ../PyEmuera.pyz --output ../supplemental-replay
```
