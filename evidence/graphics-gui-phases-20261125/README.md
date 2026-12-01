# Background clearing and sprite movement in Emuera1824+v24

[日本語](README.ja.md) · [Observation index](index.json)

Two [saved GUI fixtures](../graphics-gui-observations-20261117/README.md) were replayed with the original input bytes. Each capture followed its phase marker and preceded integer input `0` to the owned emulator window on an isolated desktop. The index records capture times and the hashes of each log and crop. Two runs of each fixture produced byte-identical phase logs and crops.

| Phase | Background clearing | Horizontal sprite position |
| --- | --- | --- |
| 1 | 4,800 red pixels and 4,792 green pixels. [Crop](gui-background-clear-01/gui_phase_1.bmp) | 20 pixels from the crop's left edge. [Crop](gui-sprite-position-01/position_phase_1.bmp) |
| 2 | 0 red pixels and 4,800 green pixels. [Crop](gui-background-clear-01/gui_phase_2.bmp) | 50 pixels after `SPRITEMOVE`. [Crop](gui-sprite-position-01/position_phase_2.bmp) |
| 3 | 0 red or green pixels. [Crop](gui-background-clear-01/gui_phase_3.bmp) | 25 pixels after `SPRITESETPOS`. [Crop](gui-sprite-position-01/position_phase_3.bmp) |

The owned process was terminated after the observations. Natural exit was unobserved. These are Native GUI observations on separate fixtures. The [historical 38 cases](../graphics-38-cases-20261117/README.md) retain their original verdicts.

See the [replay instructions](../../harness/README.md) for the Windows command and pinned Native executable.

## Removing the image button map and clearing the button

The original `gui-button-clear-01` fixture and config ran twice on separate isolated desktops. The crop showed 7,000 green pixels initially and 6,434 after `CBGREMOVEBMAP()` returned 1, with the same bounding rectangle. After `CBGCLEARBUTTON()` returned 1, no green pixels remained. Both runs produced byte-identical crops and histories at each phase. [Crops, raw logs and run receipts](gui-button-clear-01.zip)

```text
python -B harness/replay_native_button_clear.py LOCK_DIRECTORY EMUERA_EXE NEW_OUTPUT_DIRECTORY
```
