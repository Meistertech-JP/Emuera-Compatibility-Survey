# GSETPEN stop conditions

[日本語](README.ja.md)

On the pinned Emuera1824+v24, both two-argument forms with a created image stopped at line 21 with an index-out-of-range exception. The bundled source declares two arguments and accesses the third after reading the color and before assigning the pen. Both three-argument controls failed the arity check at line 9. Successful pen assignment and its rendered effects were unobserved.

New CLI runs on the pinned 3.1.0.dev1 candidate used the archived ERB and configuration. Both two-argument forms stopped at line 21 with `E_UNSUPPORTED`. Both three-argument controls stopped at line 9 with `E_ARGUMENT`. The [previous comparison index](../graphics-operator-and-regex-replays-current/index.json) retains public 3.0.0 output and historical verdicts.

The [receipt and hashes](readback.json) identify the inputs, retained Native outputs, source lines, and CLI invocation. To replay the CLI, place the referenced fixture and configuration at `ERB/GRAPHICS233.ERB` and `emuera.config` in a scratch directory with an empty `CSV` folder.
