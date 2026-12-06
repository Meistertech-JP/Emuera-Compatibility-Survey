# Unfocused input and viewport size in real Tk

[日本語](README.ja.md)

Build `657d600e` ran the original Native ERB and configuration on Windows and Alpine Linux through the reference GUI's normal startup class, `GameClient`. Both mapped windows had a measured drawing area of 760 × 461 pixels and were unfocused. The five saved logs matched Native byte for byte on both operating systems. The harness sent no keyboard or mouse input. [Fixtures](fixtures.zip) · [Execution records](readbacks.zip) · [Bindings and SHA-256](summary.json)

- The three `UIQUERY237` cases compared unfocused `GETKEY`, `GETKEYTRIGGERED`, and `ISACTIVE`, including their return values, argument evaluation counts, and `RESULT` after method invocation.
- The two `HOST247` cases confirmed that `CLIENTWIDTH` and `CLIENTHEIGHT` returned the measured 760 × 461 drawing area. `explicit_conhost` is the historical case ID. The follow-up uses real Tk.

The Native records cover the saved output. The original terminal results remain in the playlist, with the GUI results registered as follow-up observations. [Terminal and GUI replay records](../native-v24/playlist-replays-review05/README.md)

```console
python -B probe.py /path/to/product-source /path/to/PyEmuera.pyz fixtures.zip result
```
