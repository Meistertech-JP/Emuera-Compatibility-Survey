# Native grammar and supplemental readbacks

[日本語](README.ja.md)

Emuera 1.824+v24 ran the registered inputs for 96 grammar cases and 53 supplemental modes on isolated Windows desktops. These conditions previously had no Native output bound to the corresponding input. The UTF-16 files retain the original log bytes. Each index binds the case ID, condition key, receipt and log SHA-256.

Each run used the existing fixture and configuration. The launcher sent no input, retained the emitted log, and closed its owned process after the observation interval. Natural exit and unprinted state remain unverified. Runtime error locations and saved output lines have comparison rules. Follow the numbered diagnostic lines in the index for the original reason and warnings.

Reproduce an observation from the Survey root. Substitute the registered case ID and the pinned original executable. For a supplemental mode use `supplemental` in place of `syntax`.

```console
python -B tools/replay_survey.py syntax --mode native --native ../Emuera1824+v24.exe --lock-dir ../locks --case GFR_Y_ORDER_TRACE --output ../native-readback --timeout 4
```

[Grammar index](syntax/index.json) · [Supplemental index](supplemental/index.json)
