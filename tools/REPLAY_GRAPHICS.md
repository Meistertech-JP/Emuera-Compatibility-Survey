# Recheck graphics and sprite CLI observations

[日本語](REPLAY_GRAPHICS.ja.md)

Use Windows and Python 3.12.10 to reproduce the captured process exit codes and the original bytes of stdout and stderr. The runner checks the survey ZIP, verifies the selected fixture and settings against the manifest, and restores them into a fresh directory. It requires the PyEmuera build corresponding to the saved observations.

| PyEmuera build | SHA-256 | Cases |
| --- | --- | --- |
| Public 3.0.0 | `8a7b3697b97155c4dc994c8349c6756bb0401000d3bbccd8e85ff046e3774b35` | 4 setup and lifecycle cases |
| Earlier development build | `5ab5fcca17232d57b74b7eb5ab227af9a0210aec483c084cf4119f7e9c53bc05` | 84 graphics, sprite and background cases |
| Development build with sprite boundary fixes | `0804d03f6d46489ec8d3f73ff7acf4e87e1ea4b179b851b39150add71fe90059` | 6 sprite cases |

Open the [survey browser](../docs/survey-browser.html), select **Scenarios**, and copy the case ID to recheck a specific result. From the extracted survey root, run:

~~~text
python -I -B tools/replay_graphics_cli.py SURVEY_ZIP PYEMUERA_PYZ NEW_OUTPUT --survey-sha256 SURVEY_ZIP_SHA256 --case GRAPHICS234_spritedispose-expression-direct
~~~

Use the distributed survey ZIP's SHA-256. Omit `--case` to check every observation associated with the engine. You can specify multiple `--case` arguments. On a machine shared with the Native harness, pass `--coordination LOCK_DIRECTORY` to check the existing Native and measurement locks.

`NEW_OUTPUT` contains the raw streams and a JSON report. Exit 0 means the requested captured CLI observations match. A comparison difference returns exit 1 and preserves the differing streams.

The original Native logs and images remain linked from the relevant cases. The CLI comparison covers values, diagnostics and process stops. For Native image output, see the [Native harness guide](../harness/README.md), [GSAVE/GLOAD runner](../harness/replay_graphics232_exact.py), and [saved GUI observations](../evidence/graphics-gui-observations-20261117/README.md).