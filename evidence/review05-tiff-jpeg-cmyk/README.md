# JPEG-compressed and CMYK TIFF comparison

Emuera 1.824+v24 and the PyEmuera 3.2.0 candidate loaded two 16×16 fixtures, one JPEG-compressed and one uncompressed CMYK. Native Emuera, CPython and PyPy on Windows, and CPython and PyPy on Alpine Linux returned 1 from `GCREATEFROMFILE`, reported the same dimensions, and matched all 512 `GGETCOLOR` pixels. The five saved logs are byte-identical.

Windows used GDI+ and Linux used the portable decoder. The previous portable decoder rejected the JPEG-compressed TIFF and differed on all 256 CMYK TIFF pixels. The Native run used an isolated desktop and preserved the log through the final marker.

- [Original fixtures and ERB](fixture.zip)
- [Saved output log](outputlog.bin)
- [Pixels, environments, and SHA-256 records](observations.json)

To replay the PyEmuera comparison, use the registered pyz and the `tests` directory from its source archive. The final argument specifies a new result directory.

```console
python -I -B replay_tiff_jsonl.py PyEmuera.pyz fixture.zip /path/to/source/tests tiff-replay
```
