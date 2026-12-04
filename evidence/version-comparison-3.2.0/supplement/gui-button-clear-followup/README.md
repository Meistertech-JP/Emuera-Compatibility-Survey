# Green pixels after removing the button map

[日本語](README.ja.md)

The `gui-button-clear-01` GUI fixture displays an image button, removes its map and then clears the button. The measurement counts green pixels in a 100 × 70 rectangle within a 700 × 320 bottom-aligned crop.

| Observation | Map set | Map removed | Button cleared |
| --- | ---: | ---: | ---: |
| Archived native Emuera1824+v24 | 7,000 | 6,434 | 0 |
| Earlier 3.2.0 click-input candidate | 7,000 | 7,000 | 0 |
| Corrected 3.2.0 source | 7,000 | 6,438 | 0 |

Native text overlaps the rectangle after map removal. The earlier candidate placed a short history at the top. After aligning the last line with the bottom of the drawing area, text covered 562 pixels in the rectangle, compared with 566 in the native capture. Moving the corrected text mask three pixels to the right aligned all 4,238 text pixels in the crop with the native mask. The rectangle bounds and clear order agreed in this fixture.

The corrected column was measured in the Windows reference GUI before packaging. The source hashes and the locations of the native and earlier candidate evidence are in the identity record. Version 3.1.0 has no comparable reference GUI. [Build and capture identities](identity.json) · [Phase measurements](green-analysis.json) · [Input waits and outputs](source-receipt.json) · [Image after map removal](phase-2.png)
