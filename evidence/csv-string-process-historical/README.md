# Original process output for CSV string operations

[日本語](README.ja.md)

The CP932 files preserve original PyEmuera 3.0.0 stdout and stderr by case. The saved OUTPUTLOG snapshot may end before later markers leading up to a stop. The process streams show helper evaluation order, printed results, and the stop line or completion marker.

The [existing case index](../csv-string-historical/index.json) lists the inputs and original Native logs. [This index](index.json) records the compared markers and original file SHA-256 values. Internal state after a fatal error and Native natural exit are outside the observation scope.

From the package root, run this command to recompare the archived observations.

```text
python -I -B evidence/csv-string-process-historical/verify.py
```
