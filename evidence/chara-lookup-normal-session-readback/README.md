# Normal GETCHARA lookup

The two fixtures preserve the original normal lookup runs with SP-character compatibility off and on. [Input and output index](index.json) links the ERB, CSV, configuration, and Emuera and PyEmuera 3.0.0 histories. The historical judgments cover those histories.

From the survey root, provide the two pinned PyEmuera zipapps and run:

```text
python -X utf8 evidence/chara-lookup-normal-session-readback/replay.py --release /path/to/PyEmuera-3.0.0.pyz --candidate /path/to/PyEmuera-3.1.0.dev1.pyz
```

The replay compares the release history with the stored 3.0.0 history and the development candidate with the stored Emuera history. The original Emuera runs were GUI runs. This command uses their saved histories.
