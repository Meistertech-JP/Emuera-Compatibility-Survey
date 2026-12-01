# Native Emuera GUI: saved finite observations

[Image button and animation replays](../graphics-interaction-20261126/README.md). See the later runs using the same fixtures and configuration.

[日本語](README.ja.md) · [Machine-readable index](cases.json)

These nine Native-only saved conditions use fixtures distinct from the earlier 38 cases; their configuration file is shared. They do not change those case verdicts, establish PyEmuera agreement, or prove complete functionality. The table links each ERB, configuration, UTF-16 Native history, and image crops. Neither the engine nor the original ZIP is included.

History values, visible appearance and internal image values are separate observations. Crops are reduced portions of the screen and do not prove all pixels or exact screen coordinates. Natural exit was not observed in any condition. For images without individual capture receipts, filenames and file modification times do not establish source, phase, capture time or action order. Saved capture records do not retrospectively authenticate operating-system state or input-event timing.

| Condition and finite observation | Inputs, history and crops |
|---|---|
| `gui-cbgsetg-01`：The log records creation, clearing and CBGSETG for a 64×48 image. A thin red area appears at the bottom; the crop alone does not establish its origin or the whole rectangle. | [ERB](cases/gui-cbgsetg-01/ERB/SEARCHBOUND01.ERB) · [config](cases/gui-cbgsetg-01/emuera.config) · [Native](cases/gui-cbgsetg-01/native-history.bin) · [crop1](cases/gui-cbgsetg-01/images/gui-client-crop.png) |
| `gui-sprite-paint-01`：The image creation, blue clear, red brush and rectangle, sprite creation and background placement each returned 1. The crop shows a blue area with a red area inside; exact screen coordinates and all pixels are not established. | [ERB](cases/gui-sprite-paint-01/ERB/SEARCHBOUND01.ERB) · [config](cases/gui-sprite-paint-01/emuera.config) · [Native](cases/gui-sprite-paint-01/native-history.bin) · [crop1](cases/gui-sprite-paint-01/images/gui-image-crop.png) |
| `gui-background-clear-01`：The history records two image placements, range removal and clearing. The saved crops show red and green, green only, and neither color. No individual capture receipts bind those images to phases, sequence, process or time. | [ERB](cases/gui-background-clear-01/ERB/SEARCHBOUND01.ERB) · [config](cases/gui-background-clear-01/emuera.config) · [Native](cases/gui-background-clear-01/native-history.bin) · [crop1](cases/gui-background-clear-01/images/phase1-crop.png) · [crop2](cases/gui-background-clear-01/images/phase2-crop.png) · [crop3](cases/gui-background-clear-01/images/phase3-crop.png) |
| `gui-button-01`：The history records the button sprites, map and button setup. The crop shows a magenta area, but lacks a capture receipt or recorded cursor/input; its filename does not prove hover or a click. BUTTON_RESULT and the following marker are absent. | [ERB](cases/gui-button-01/ERB/SEARCHBOUND01.ERB) · [config](cases/gui-button-01/emuera.config) · [Native](cases/gui-button-01/native-history.bin) · [crop1](cases/gui-button-01/images/button-hover-crop.png) |
| `gui-button-mousekey-01`：The INPUTMOUSEKEY history records RESULT:0–:4 as 1,1048576,62,-176,7 and reaches the following marker. The magenta crop has no capture receipt; its simultaneity with a specific operation, actor or time is unconfirmed. Ordinary INPUT is separate. | [ERB](cases/gui-button-mousekey-01/ERB/SEARCHBOUND01.ERB) · [config](cases/gui-button-mousekey-01/emuera.config) · [Native](cases/gui-button-mousekey-01/native-history.bin) · [crop1](cases/gui-button-mousekey-01/images/button-click-crop.png) |
| `gui-button-clear-01`：The history records return 1 for map removal and button clearing. Green appears in crops 1 and 2, but not 3. Crops 2 and 3 have phase, capture-time bracket and SHA records; crop 1 lacks an individual receipt. Another Emuera-named process was reported briefly; its origin and temporal overlap are unconfirmed. | [ERB](cases/gui-button-clear-01/ERB/SEARCHBOUND01.ERB) · [config](cases/gui-button-clear-01/emuera.config) · [Native](cases/gui-button-clear-01/native-history.bin) · [crop1](cases/gui-button-clear-01/images/phase1-crop.png) · [crop2](cases/gui-button-clear-01/images/phase2-crop.png) · [crop3](cases/gui-button-clear-01/images/phase3-crop.png) |
| `gui-sprite-position-01`：The history records sprite initial position (0,0), and the crop shows a red area. The later SPRITEMOVE and position reset in the fixture have no reached marker in the retained history; the later positions are unobserved. | [ERB](cases/gui-sprite-position-01/ERB/SEARCHBOUND01.ERB) · [config](cases/gui-sprite-position-01/emuera.config) · [Native](cases/gui-sprite-position-01/native-history.bin) · [crop1](cases/gui-sprite-position-01/images/phase1-crop.png) |
| `gui-draw-copy-mask-01`：GDRAWG, GDRAWSPRITE, GDRAWGWITHMASK with a white mask, and GSETCOLOR each returned 1. The four values in the history are internal image samples, distinct from the red, green and blue visible regions in the reduced crop. The white point, all pixels and transparency boundaries are not established by the crop. | [ERB](cases/gui-draw-copy-mask-01/ERB/SEARCHBOUND01.ERB) · [config](cases/gui-draw-copy-mask-01/emuera.config) · [Native](cases/gui-draw-copy-mask-01/native-history.bin) · [crop1](cases/gui-draw-copy-mask-01/images/draw-crop.png) |
| `gui-animation-01`：The history records return 1 for animation creation, two added frames, timer and placement. Saved crops show cyan and yellow areas but have no individual receipts; continuity in one process, switching order, period and exact capture times are not established by the images. | [ERB](cases/gui-animation-01/ERB/SEARCHBOUND01.ERB) · [config](cases/gui-animation-01/emuera.config) · [Native](cases/gui-animation-01/native-history.bin) · [crop1](cases/gui-animation-01/images/frame-a-crop.png) · [crop2](cases/gui-animation-01/images/frame-b-crop.png) · [crop3](cases/gui-animation-01/images/frame-c-crop.png) |

Each image in `cases.json` states whether a capture record exists. Where present, the index summarizes the UTC bracket, phase and SHA; these are not the input-event time. Filenames alone do not establish image content or ordering.

## Saved bytes and verification

`native-history.bin` is the unmodified original log, readable as UTF-16 with BOM. ERB and configuration are also byte copies. Recorded pre/post input hashes and copied bytes were checked. History, images and hashes do not by themselves establish third-party replay or author authenticity.

From this directory, verify the complete file set and hashes as follows. Check the manifest SHA through a separately trusted channel.

```text
python -I -B tools/file_set_manifest.py verify --manifest manifest.json --root gui=.
```

## Rights and limits

See the [original license included with Emuera](LICENSES/Emuera1824-v24-license-original.txt). This attributes material associated with the reference implementation; it does not establish the copyright holder or license for all survey fixtures, documents and newly authored code. The original ZIP and executable are not included; the NOTICE accompanying that separate ZIP does not describe this bundle. Publication terms still need review.
