# Character-data query command registration

[日本語](README.ja.md)

Native Emuera executed the command forms of CHKCHARADATA (five conditions) and FIND_CHARADATA (six conditions). Public PyEmuera 3.0.0 stopped before execution at the first CHKCHARADATA, line 20 of the original shared fixture, under strict loading. The public query result values were unobserved.

The eleven retained invocation lines were checked against the tokenizer and the command and syntax registries in the pinned engines. Under the original configuration, public 3.0.0 rejects both unregistered command names before evaluating arguments or opening character data. The pinned 3.1.0.dev1 candidate registers both names as commands. Expression calls use a separate registry.

A standalone FIND_CHARADATA probe separately reproduced the load refusal at line 10. Its assignment control completed under the same settings. The [original comparison index](../charquery226-01-original-historical/index.json) retains the historical verdicts and Native observations.

[Eleven sites and evidence hashes](readback.json) · [Standalone probe](probe/PROBE.ERB) · [Control](control/PROBE.ERB)

For replay, use an empty work directory. Copy either probe or control to `ERB/PROBE.ERB` and the [shared configuration](../charquery226-01-original-historical/shared/inputs/emuera.config) to `emuera.config`. Run `python -I -B <3.0.0.pyz> <work-directory>`. The engine SHA-256 is in the receipt. Use separate work directories for the two arms.
