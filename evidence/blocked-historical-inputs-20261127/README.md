# Inputs of interrupted trials

These are the original inputs of three DEC, CONVERT, and Unicode cases. The [index](index.json) records the paths used at execution, run modes, and SHA-256 values. The offline browser also shows the input files on their case pages.

Use the associated valid comparisons and follow-up observations for the observed behavior.

The [original stop records](original-observer-stops.json) cover the five completed CONVERT and Unicode runs. They link the retained raw outputs to each original input and identify the observed markers and stop lines. The later trials in the [comparison guide](../successor-boundary-followups/README.md) use corrected observers and cover the radix and substring behavior after the original stops.

```console
python -I -B -X utf8 evidence/successor-boundary-followups/verify.py
```
