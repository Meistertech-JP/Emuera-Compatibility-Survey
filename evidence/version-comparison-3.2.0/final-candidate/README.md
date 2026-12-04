# Replay of the final PyEmuera 3.2.0 pre-release candidate

[日本語](README.ja.md)

All three source archives contain the zipapp with SHA-256 `2747acdd6dc15bd4081c2a66c6bef67c40e62cd5be187631e14047d8ddbf00e2`. The source ZIP used for the four initial playlists was `3fe1b9b9ceb0ff0ff2b7a144d5551583afd4706e8e41bef7b9a4210907e5b9b9`, with reference GUI tree `6a7711ebb6081386faf9e6cf6f4d0cb88e86eeb032e69264da7a89346ab70e30`. The intermediate source ZIP with updated guides was `2cedefa1a9aacdcea7f3e2357e48b8d894fdc0e62f935b65e7713c7ff8d2dc12`. The distributed source ZIP after the hover correction is `54989d33c4d6e2abce7dfc6e10723113d0b4436a9fcfddb4cf9d08c32a41a734`, with reference GUI tree `fcc2fa4bbcf233ec370ee937e25e4eb381f9d015b875e65dbddefb52c2204132`. A normal `regression --engine` restores all 4,057 files from this distribution. The earlier 4,071-ID click-input build and the 4,098-ID frozen candidate use distinct zipapps.

The main playlist used the archived 3.1.0 observations. Grammar and supplemental modes check saved observations previously compared on both builds. The formal regression comparison uses the archived 3.1.0 outcomes for shared IDs.

| Playlist | IDs | Observation |
| --- | ---: | --- |
| main | 2,898 | 2,301 original conditions and six controls. Unexplained conditions: 0 |
| regression | 4,098 | PASS / SKIP / FAIL / ERROR = 4085 / 8 / 2 / 3. Changed outcomes across 3,925 IDs shared with 3.1.0: 1 |
| syntax | 114 | Cases differing from the stored observations: 0 |
| supplemental | 83 | Modes matching the stored observations: 83 |

[Summary and hashes](summary.json) · [Main case IDs](main.jsonl) · [Condition outputs](main-runs.jsonl) · [Formal results](regression.jsonl) · [Grammar](syntax.jsonl) · [Supplemental modes](supplemental.jsonl)

Retrieve the main run streams and written files by SHA-256. Look for `bytes/<SHA>` in the [additional outputs](main-outputs.zip) or the [historical capture](../executions.zip). The [grammar capture](syntax-captures.zip) contains the streams and logs referenced by each grammar case. Supplemental observations normalize line endings and the game directory and retain raw hashes. Formal test rows contain the ID, outcome and skip reason from the product runner.

The formal ledger retains every initial verdict. The GUI correction gives the opaque CBG map precedence over overlapping HTML titles. All six affected existing IDs passed on the corrected GUI, and a separate fully transparent fixture passed. Eleven variant routes, one image demo and the button-clear measurement used the original GUI. Focused serial outcomes on the original source, by ID and in attempt order: test_jsonl_api.JsonlApi.test_interrupt_during_wait_is_not_a_successful_result PASS, test_jsonl_v2_process.SessionProcess.test_attach_two_screens_inputs_and_eof PASS, test_jsonl_v2_process.SessionProcess.test_scoped_reload_preserves_caller_wait_and_reboot_replaces_vm PASS, test_reference_gui_animation.AnimationPresentation.test_ordinary_hidden_and_shown_countdown_in_both_redraw_modes PASS. [Initial exceptions and focused follow-ups](initial-failures.json) · [GUI ledger](gui.jsonl) · [Hover evidence and native window captures](PyEmuera-3.2.0-tooltip-evidence.zip) · [English browser](../../../docs/survey-browser.html#gui-en)

The 129 independent CLI pairs used a custom title in 113 conditions, a direct entry in 15 and a registry observation in one. They used neither the changed default title and macro input nor GUI or translation paths. The 1,103 recorded objects were verified by digest and retained with their original build identities.

For 222 main scenarios the recorded condition does not establish a downstream value. The 129 independent paired follow-ups and nine earlier GUI fixtures retain their historical build and capture information. [Earlier comparison](../README.md)
