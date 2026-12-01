# Recheck saved display and character-list observations

[日本語](README.ja.md)

The index connects 20 display-line cases, 18 character-list cases, and 17 PRINTPLAIN-family cases to their original inputs and retained output. Case slices come separately from display history and redirected stdout. Three error cases also record the stopping line and diagnostics.

Run from the extracted package root.

```text
python -B tools/verify_display_batches.py
```

The [comparison index](index.json) contains each case slice and links to the input, output, and retained replay receipts for five batches. Earlier text that remains in redirected stdout and earlier text removed from display history are distinct observations. The original logs retain their line wrapping, positioning, diagnostic wording, and output boundaries.

This command checks the saved evidence offline. Live engine execution, pixel equivalence, Native natural exit, and unobserved post-fault state are outside its scope.

In a [separate replay](replay.json), released PyEmuera 3.0.0 reproduced the original stdout, stderr, and exit status for all five batches. The package also includes the development run's results and original streams.


## Replay the bundled inputs through the CLI

Use Windows and Python 3.12.10. The runner restores the survey ZIP inputs and settings for five shared launches covering 55 cases. With public 3.0.0 it compares stdout, stderr, exported history and exit status with the stored receipts. With candidate 653e it verifies four ASCII-space rows against the saved Native history and compares the rest of the captured bytes.

Add `--case DISPLAYLINES202_C202_01` to inspect a specific case. The output ZIP contains the per-case history comparison and the original streams from each shared launch.

~~~text
python -I -B evidence/verified-display-batches/replay_display_batches.py SURVEY.zip PYEMUERA.pyz NEW-EVIDENCE.zip --survey-sha256 SURVEY_SHA256
~~~