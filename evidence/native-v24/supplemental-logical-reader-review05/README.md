# Supplemental replay against Native Emuera

This replay compares PyEmuera 3.2.0, with the logical-line reader and `_Rename.csv` corrections, against preserved Emuera 1.824+v24 logs. The 83 modes ran on Windows 10 with CPython 3.12.10 and Alpine Linux with CPython 3.14.10. Both runs matched 51 modes within their observed scope and left 32 modes unverified.

The 27 newly verified modes cover 20 substitutions, two continuation outputs, and five invalid continuation rejections. The comparator preserves whitespace and line order and removes only the Native exception type prefix from the rejection reason. The five Native rejection logs supply the reason without a line number. Host startup messages and natural Native process termination are outside the scope of these 27 comparisons.

The [replay index](replays.json) records the engine, environment, and receipt fingerprints. The [Windows](windows-cases.jsonl) and [Linux](linux-cases.jsonl) receipts record the scope, checked values and sources, outcome, and unverified observations for each case. See also the [preceding candidate's analysis transcript comparisons](../supplemental-analysis-review05/README.md).

```console
python -B tools/replay_survey.py supplemental --engine ../PyEmuera.pyz --output ../supplemental-replay
```
