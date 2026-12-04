# TINPUTDEFAULTSIDEFX01 Native timing follow-up

[日本語](README.ja.md)

Replay condition `42dfe37630633a395d4c4bb8dbc2d05688cec8e92224a97fa706b2c830688c69` uses the archived [ERB](../../../csv-decl-tinput-historical/TINPUTDEFAULTSIDEFX01/TINPUTDEFAULTSIDEFX01.ERB) and [configuration](../../../csv-decl-tinput-historical/TINPUTDEFAULTSIDEFX01/native-run01/emuera.config). The ERB requests a 10,000 ms timeout with `TINPUT`. The saved scoped behavior verdict is `matched_scoped`. This follow-up registers one Native execution and its timing without adding a timing verdict. [Compatibility records](../../../../compatibility/records.jsonl) · [Previously selected observations](../../batch-summary.json)

| Source | Selected behavior | Measurement |
| --- | --- | --- |
| [Native Windows re-observation](observation.json) | `TIMEOUT_SENTINEL`, `RESULT=41`, `RESULT:1=42`, continuation marker. The default expression returned 41 and incremented `RESULT:1` once. | The observer started immediately after process creation. The last incomplete read was at 10,468.954 ms and the first complete post-timeout `OUTPUTLOG` read was at 10,490.059 ms. |
| [Saved PyEmuera Windows observation](../windows.json) | Same timeout branch, default expression side effect and continuation, selected at the following input wait. | 10,000 ms, from the host receiving `input.requested` to receiving `input.expired` for that input ID. |
| [Saved PyEmuera Alpine Linux observation](../linux.json) | Same timeout branch, default expression side effect and continuation, selected at the following input wait. | 10,002 ms, from the host receiving `input.requested` to receiving `input.expired` for that input ID. |

The [new Native log](native-outputlog.bin) and the [archived Native run 1](../../../csv-decl-tinput-historical/TINPUTDEFAULTSIDEFX01/native-run01/emuera.log) and [run 2](../../../csv-decl-tinput-historical/TINPUTDEFAULTSIDEFX01/native-run02/emuera.log) logs share SHA-256 `99c77f23803a06247ce8ac6745c80cdaf1975f6f999c23d2e5ee0deb0d8d1e30`. The pinned Native executable SHA-256 is `14cf28c137c6b76396c4d02fcb23ba6a31132301ce1fe0fcbab8c9f1c29d8964`. The archived runs supplied behavior evidence without an elapsed-time measurement. The measurement endpoints differ between Native and PyEmuera, so the results do not establish equal timer precision.

## Reproduce the Native observation

From the Survey root in a full Git checkout on Windows, run the [isolated observer](observe_native.py). The output directory must be new and outside the checkout.

```powershell
python -I -B -X utf8 evidence/review05-print-save-timeout/TINPUTDEFAULTSIDEFX01/native-timing/observe_native.py --out ../tinput-default-sidefx01-observation
```

The observer acquires the shared Native lock, launches the pinned executable once in its own desktop, and collects the log without sending keys or switching desktops. At the following `INPUT`, it closes the process it owns. Use `--verify-only` in place of `--out` to check the archived inputs without launching Native.
