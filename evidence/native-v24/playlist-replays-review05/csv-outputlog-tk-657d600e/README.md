# OUTPUTLOG and GUI wrapping in the CSV case

[日本語](README.ja.md)

The real Tk reference GUI on Windows and Alpine Linux ran build `657d600e` with the original ERB, CSV and configuration for `CSV_REMAINING_00_GATE_OWN_NORMAL_OFF_20261116`. The configured window width was 760 pixels, and the measured drawing area was 757 pixels wide on both platforms. [Fixture](fixture.zip) · [Native log reference](native.json) · [Raw GUI logs](readbacks.zip)

| Environment | Saved lines | Raw comparison with Native | Text after joining wrapped rows |
| --- | ---: | --- | --- |
| Native on Windows | 183 | Reference | 150 lines |
| PyEmuera with real Tk on Windows | 183 | Byte-for-byte match | All 150 lines match |
| PyEmuera with real Tk on Alpine Linux | 186 | Different wrap positions | All 150 lines match |

The comparison joins only adjacent rows recorded in each capture's `soft_wrap_spans`. It preserves the characters and their order. The empty element after the final line terminator is excluded from line counts.

A separate real Tk window measured the first differing wrap. Windows selected the requested MS Gothic font and measured 756 pixels at 84 characters and 765 pixels at 85. Linux selected Noto Sans CJK HK and measured 755 pixels at 73 characters and 766 pixels at 74. Crossing 757 pixels predicts the saved break on each platform. [Windows observations](windows.json) · [Linux observations](linux.json)

This comparison concerns logs saved by the GUI. The main playlist's terminal result is retained under its original conditions.

To reproduce, extract the fixture into an empty writable directory and start the reference GUI from the product distribution. The script runs without input. It writes `.pyemuera/logs/emuera.log` inside the extracted fixture.

```console
python -m tools.reference_gui "/path/to/extracted-fixture" --engine "/path/to/PyEmuera.pyz"
```
