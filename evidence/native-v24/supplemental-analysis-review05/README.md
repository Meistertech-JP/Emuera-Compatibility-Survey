# Native transcripts for 24 supplemental modes

The pinned Emuera 1.824+v24 executable ran the existing preprocessing, macro and debug fixtures on an isolated Windows desktop. The 23 analysis cases produced `Analysis.log`. The normal debug case produced `emuera.log`. This comparison covers the transcripts. The receipts also record that the harness ended the owned process after capture.

Match [capture identities and input conditions](native-inputs.jsonl) to the [comparison transcripts](observations.zip) using case IDs. The comparison transcripts transcode Native UTF-16 to UTF-8 and make the ERB path relative to the fixture in analysis loading and warning lines. The stored line endings and other text are preserved. The comparator converts each CRLF to LF.

The corrected PyEmuera build matched all 24 transcripts on Windows and Alpine Linux. Eight of these modes reported different diagnostics on the earlier review-05 build. Of the 83 supplemental modes, 24 matched within the observed scope and 59 remain unverified. The [replay receipts](replays.json) identify both builds, the earlier output, and the missing observations by case.

To observe a case again on Windows, run the following from the extracted Survey tree with the pinned reference executable and a dedicated lock directory.

```console
python -B tools/replay_survey.py supplemental --mode native --native ../Emuera1824+v24.exe --lock-dir ../locks --case SUP_MACRO_SINGLE_IDENTIFIER_ANALYSIS_20261115 --output ../native-analysis
```
