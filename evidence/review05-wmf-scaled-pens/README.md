# Scaling WMF pens

[日本語](README.ja.md)

We imported seven scaled WMF line, polygon, and rectangle conditions in Emuera 1.824+v24 and captured the image dimensions and all `GGETCOLOR` values from ERB. We compared the Windows GDI+ import canvas and the portable decoder using CPython and PyPy on Windows and Linux. [Input and engine hashes](summary.json)

| Operation | Portable result |
| --- | --- |
| Zero-width pen on a line, polygon, and rectangle | All pixels matched Emuera in three conditions |
| Width-one rectangle at 2× scale | All pixels matched Emuera. Before the fix, 48 pixels differed |
| Width-one line and polygon enlarged beyond one pixel | The wide strokes in these two conditions are unsupported |
| Width-one rectangle with fractional anisotropic pen scaling | The single condition is unsupported. Before the fix, 40 pixels differed |

The Windows GDI+ path matched Native pixels in all seven conditions. The updated zipapp also reproduced the earlier 19 rectangle conditions through JSONL v2 on Windows and Linux. [Native log and observed readbacks](readbacks.zip)

To reobserve Emuera, extract [fixture.zip](fixture.zip) to a work directory and run its ERB. To replay the PyEmuera comparison, use `native-outputlog.bin` from `readbacks.zip`.

```console
python -B compare_scaled_pens.py PyEmuera.pyz fixture.zip native-outputlog.bin comparison.json
```
