# Archived array and string search observations

Eight requirements cover 52 conditions, with expression and statement forms identified separately. The [readback](observations.json) records fixture lines, archived output and PyEmuera SHA-256 values. The Native log comes from a shared run, so each condition shows the later `DONE` marker recorded during the same run.

From the extracted root, run the following to compare the requirement cards with the inputs and archived output in the ZIP.

~~~text
python -I -B evidence/search-range-requirements/verify.py SURVEY_ZIP
~~~

[日本語](README.ja.md)
