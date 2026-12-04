# PyEmuera 3.2.0 review-05 observations

[日本語](README.ja.md) · [Survey browser](../../../docs/survey-browser.html) · [Replay instructions](../../../harness/playlists/README.md)

The Windows and Alpine Linux results reference the same `PyEmuera.pyz` SHA-256. The formal regression receipts also identify the test source ZIP. Native Emuera1824+v24 observations come from Windows.

| Record | Contents |
| --- | --- |
| [Counts and build identity](summary.json) | Per-OS counts, record hashes, build identity, and environments |
| [Main scenarios](main.jsonl) | Per-OS comparisons for 2,898 cases and additional observations for 222 |
| [Formal product regression](regression.jsonl) | Per-OS test outcomes and skip reasons |
| [Syntax](syntax.jsonl) | Diagnostics, stopping positions, and output comparisons for 114 cases |
| [Supplemental](supplemental.jsonl) | Output and expected-result comparisons for 83 modes |

Each case's `native_compatibility` contains the comparison with saved Native observations. The previous comparison with PyEmuera 3.1.0 remains under `platforms`. `platform_comparison` compares Windows and Linux captures of the same 3.2.0 build, accounting for encoding, line endings and registered output-log snapshot names. Remaining differences are recorded.

The additional records for 222 cases preserve the original observations and document restored inputs, newly checked values and reachable stops. Each record identifies any remaining observation gaps.

The Linux reference GUI can decode JPEG images. Some JPEG pixel values differ from Native Emuera, including color differences for CMYK JPEGs. The portable path lacks WMF, EMF, and some TIFF and ICO variants that Emuera accepts. ERB can observe pixel differences through `GGETCOLOR`.

The Native expectations used in this report are preserved in [native-expectations](native-expectations/). The replay tools use the [current expectations](../../../cases/native-expectations/) for new comparisons.
