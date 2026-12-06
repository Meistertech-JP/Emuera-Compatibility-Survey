# Selected variables at a diagnostic stop

[日本語](README.ja.md)

Eight GETCONFIG and GETCONFIGS cases compare RESULT and RESULTS. Four STRJOIN cases also compare four elements of the local array JJ. The checks include argument evaluation order and the diagnostic location and reason. [Native sources and fixture hashes](source.json)

The Native expectations come from debugger values retained in the survey register. Its source records describe the available register entries and the original debugger captures. Natural termination in Native was not observed.

The PyEmuera adapter starts the ordinary CLI and reads the selected values when the exception is raised. It preserves the ERB, settings and inputs and lets the CLI report the exception normally. The [main replay index](../main.json) links to the receipts and streams on both platforms. Run this command from the Survey root to replay an individual case.

```console
python -B -X utf8 tools/replay_survey.py main --engine ../PyEmuera.pyz --case STRJOIN_METHOD_STOP_STRJOIN_NEGATIVE_COUNT_20261116 --output ../strjoin-stop
```
