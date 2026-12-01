# Image buttons and animation in Emuera1824+v24

[日本語](README.ja.md) · [Observation index](index.json) · [ERB fixtures and configuration](../graphics-gui-observations-20261117/README.md)

Each of the three saved fixtures was replayed twice with its original ERB and configuration. Display crops came from the Native process on an isolated desktop. Mouse messages went directly to that process's display window.

| Condition | Observed behavior | Example crops and raw log |
| --- | --- | --- |
| Animation | The display alternated between cyan and yellow while waiting for input. Both runs showed the same color sequence across 25 crops. | [Cyan](assets/84161daa894893d502d0756700ad8e6721e290df8fade363431323c7782e2684.bmp) · [Yellow](assets/567603d229f9c55d88b8fc5dabe0598242a27fb1fa143ad7408233680e096e7f.bmp) · [Log](assets/38699884cd3262c9832c87ad9ef4bd9e5751affe382a6794b4540536e511161f.bin) |
| Image button and `INPUT` | The button changed from green to magenta. The following line was not reached during the three-second observation after the click. | [Before move](assets/10619d4af3d82fecb27c422db2ebf632b9fbc2eda629c720f2d3da1d98db00c4.bmp) · [After move](assets/ad79e5888efa55acfc37701ae0a80c1fb57dde639fc7f600be8ee67339d0d3b8.bmp) · [Log](assets/2f74652a11ec3bbcb6c585f93e06ffb2866c76ddd6bc359a495e932616eb19b5.bin) |
| Image button and `INPUTMOUSEKEY` | The button changed from green to magenta. A left click wrote `1,1048576,69,-176,7` to `RESULT:0` through `RESULT:4` and execution reached the following line. | [Before move](assets/3ceeceb8f34f44ca91953b7a4a670ab9862827f2724953b8f5cf6a1a0eeb1aa1.bmp) · [After move](assets/044bd6c7277cffe7dd1bbccffa49e8eb87b0edd90b6607ad1d3d34675c387b7a.bmp) · [Log](assets/bd88b9655888f2ef56cdb029aa3bf1c26a6a67cb23f72dd8210eb4914734cada.bin) |

Raw logs are UTF-16 with a BOM. The index links every capture and records color counts, time windows, and the executable and input SHA-256 values. Identical crops share a file.

Exact animation transition times remain unmeasured. The button map contains only ID `7`, leaving boundary behavior untested. The harness terminated the owned process after observation. These are supplementary Native GUI observations. The [38 historical cases](../graphics-38-cases-20261117/README.md) retain their original verdicts. [Component notices](../../LICENSES/README.md)

## Positive control in the same input wait

With the original `gui-button-01` fixture and config, the history stayed unchanged for three seconds after clicking image button ID 7. Entering `23` in the same process then produced `BUTTON_RESULT=23` and `BUTTON_AFTER_CLICK`. The harness sent the messages directly to windows owned by the process on an isolated desktop.

In the Native source, `MoveMouse` in `EmueraConsole.cs` highlights the image button and clears the text button's `selectingButton`. In `MainWindow.cs`, `mainPicBox_MouseDown` uses `SelectedString` from a text button to submit ordinary numeric input. The image map's ID is returned through the separate `INPUTMOUSEKEY` path.

[Control run receipt](input-control.json) · [Raw log after numeric input](input-control.log)

[Image button removal and clearing](../graphics-gui-phases-20261125/README.md#removing-the-image-button-map-and-clearing-the-button)

## Replay

Run from the repository root on Windows. Use the existing shared lock directory and a fresh output directory for each run. The scripts check the pinned Native executable before launching it.

```text
python -B harness/replay_native_animation.py <shared-lock-dir> <Emuera1824+v24.exe> <new-output-dir>
python -B harness/replay_native_image_button.py gui-button-01 <shared-lock-dir> <Emuera1824+v24.exe> <new-output-dir>
python -B harness/replay_native_image_button.py gui-button-01 <shared-lock-dir> <Emuera1824+v24.exe> <new-output-dir> --numeric-control
python -B harness/replay_native_image_button.py gui-button-mousekey-01 <shared-lock-dir> <Emuera1824+v24.exe> <new-output-dir>
```
