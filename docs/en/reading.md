# Reading a survey record

[日本語](../ja/reading.md) · [Overview](../../README.md) · [Data guide](results.md)

The survey uses several records for one command. They answer different questions.

| Record | What it identifies |
| --- | --- |
| Target | One typed behavior, such as `command_or_syntax:PRINTW` or `expression_function:STRLENSU`. A command and an expression function keep separate targets when they share a name. |
| Requirement | One check attached to a target. There are 3,359 requirements across the 694 primary targets. A listed requirement points at selected evidence. It does not by itself make the original observation independently reproducible. |
| Case | One scenario or condition, such as `PRINTW01`. The 2,898 main scenarios retain the verdict recorded when the scenario ledger was closed. Grammar cases and supplemental modes are separate populations. |
| Run | One indexed execution, archived observation, projection, or VM replay for an identified build. `compatibility/runs.jsonl` has 4,082 rows. Several rows can come from one execution. |
| Observation | A value read from one channel of a run: standard output, a display log, a saved screen, a diagnostic, or another recorded channel. The channel and its scope stay with the value. |
| Comparison | A paired reading of two observations under a stated rule and scope. A new comparison is registered in `compatibility/records.jsonl`. |
| Evidence | A file, archive member, or retained original identified by path and SHA-256. The [provenance note](provenance.md) separates files in this distribution from originals retained elsewhere. |

## Original verdicts and later observations

For PyEmuera 3.2.0, recomparison of saved terminal output matched 2,544 of the 2,898 main scenarios; 354 were unverified by that route. Separate observations completed the required finite scope for all 2,898. Keep these results distinct from the original verdict table below. They do not rewrite it. See the [results guide](results.md) and [additional observation records](../../evidence/native-v24/main-review06/README.md).

The scenario ledger records one historical verdict per main scenario:

| Historical verdict | Scenarios |
| ---: | ---: |
| `matched_scoped` | 1,711 |
| `different_scoped` | 1,071 |
| `unverified` | 99 |
| `blocked` | 17 |

These 2,898 verdicts are the original scenario classifications. A target also has its own finite-scope decision, stored separately from the scenario verdict. One target can have cases in more than one class. The counts and the 116 unverified or blocked cases are explained in [How to read the results](results.md).

A later run is added under the same case ID. `PRINTW01` shows the pattern. Its historical verdict stays `matched_scoped`. The version index then adds saved PyEmuera 3.0.0 and PyEmuera 3.1.0.dev1 runs, each identified by the executable SHA-256. Those runs describe what was captured at that time. They do not rewrite the historical verdict.

Corrections to an older explanation are stored beside the original evidence as scope corrections. The prior wording is identified by its SHA-256.

## Conditions that were not reached

Some cases record that the command body, a GUI operation, or a later part of the condition was not observed.

- Three historical cases have successor observations in [`evidence/successor-observations/`](../../evidence/successor-observations/index.html). The successor record is a later observation. The original case keeps its original verdict.
- Thirty-eight graphics cases among the historical unverified set have original Native records and limited observations in [`evidence/graphics-38-cases-20261117/`](../../evidence/graphics-38-cases-20261117/README.md). Two GCLEAR cases also have a later Native GUI attempt. Those records do not convert the original finite comparison into a full match.
- GUI-only observations, including saved images, backgrounds, and buttons, are indexed from [`evidence/graphics-gui-observations-20261117/`](../../evidence/graphics-gui-observations-20261117/README.md) and `compatibility/gui-followups.json`. A crop shows what was inside the captured frame.
- Host and console differences, such as the recorded LOADGLOBAL truncation inputs, stay with the case that measured them. The [case history](../../compatibility/case-history.html) shows the Native text and JSON forms separately.

When a lookup reports that a projection has no observation key, that statement applies to the projection being read. Another bundle can still hold a log for the same case. The evidence links on the case are the list to follow.
