# Half-pixel ties on an EMF polygon edge

[日本語](README.ja.md)

Emuera 1.824+v24 loaded three 32×31 EMF images. The ERB read all 2,976 pixels with `GGETCOLOR`, and `GCREATEFROMFILE` returned 1 for each image. In the earlier portable renderer, two samples on a downward-sloping triangle edge placed the pen one row too high.

| Coordinates | Native RGBA | Previous portable RGBA |
| --- | --- | --- |
| (11, 5), (19, 10) | (32, 160, 160, 255) | (240, 64, 0, 255) |
| (11, 6), (19, 11) | (240, 64, 0, 255) | (0, 0, 0, 0) |

The archive contains the complete RGBA output for all three images from the preceding zipapp's portable decoder. Each pixel can be compared with the corresponding value in the Native ERB log. [Pre-correction pixels and zipapp SHA-256](previous-portable-rgba.zip)

Windows GDI and the portable renderer placed all three vertices at the same sixteenth-pixel coordinates. Widening the path and filling the outline with the nonzero winding rule reproduced the GDI+ canvas. The correction applies the GDI row-fill rule, which includes the left boundary and excludes the right, when traversing a descending edge by columns.

With the corrected zipapp, the ERB output logs for the triangle and its two controls matched Native byte for byte on CPython and PyPy on Windows and Alpine Linux. The reference GUI displayed the images in actual Tk windows. The receipts also compare the pixels of the Tk photos attached to the canvas, the transferred source images, and the return of integer input 23. The displayed image dimensions are recorded separately from the original dimensions. The Native harness captured the completion marker and log before terminating the isolated process. [ERB and three images](fixture.zip) · [Results by environment](summary.json) · [Original readbacks](readbacks.zip)

A separate test uses the 8,197 inputs from the earlier [affine join diagnostic](../review05-emf-affine-joins/README.md). The earlier record found differences in 808 conditions. On the build immediately before this correction, one condition still differed at four pixels. After the correction, the portable renderer on Windows and Linux matched the Windows GDI+ results for all 7,962,477 pixels. The direct Native ERB run covers the three images above. [Inputs and RGBA hashes for the GDI+ comparison](controls.zip)

Extract the matching product source ZIP and run the following in an environment with a working Tk display. Use a new directory for the results.

```console
python -I -B check_candidate.py /path/to/product-source /path/to/PyEmuera.pyz /path/to/new-results --controls
```
