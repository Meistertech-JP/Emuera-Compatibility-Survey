# RESULT and RESULTS after expression and command calls

[日本語](README.ja.md)

The table links 36 requirement IDs to new observations from Emuera1824+v24, PyEmuera 3.0.0 and a fixed 3.1.0.dev1 build. Each row covers one successful call. V is the returned value, N is RESULT, S is RESULTS:0, and A counts helper evaluations. The table shows the common observation across all three engines. Each run includes the original inputs and output. The historical survey verdicts remain as recorded. Error paths and argument order require separate observations.

| Requirement | Call | Common observation |
| --- | --- | --- |
| REQ1590 | `MIN` (expression_function) | `V=-3 N=917 S=keep A=2` |
| REQ1595 | `MAX` (expression_function) | `V=7 N=917 S=keep A=2` |
| REQ1600 | `ABS` (expression_function) | `V=7 N=917 S=keep A=1` |
| REQ1610 | `SQRT` (expression_function) | `V=5 N=917 S=keep A=1` |
| REQ1615 | `CBRT` (expression_function) | `V=3 N=917 S=keep A=1` |
| REQ1620 | `LOG` (expression_function) | `V=0 N=917 S=keep A=1` |
| REQ1625 | `LOG10` (expression_function) | `V=2 N=917 S=keep A=1` |
| REQ1630 | `EXPONENT` (expression_function) | `V=1 N=917 S=keep A=1` |
| REQ1635 | `SIGN` (expression_function) | `V=-1 N=917 S=keep A=1` |
| REQ1700 | `GETBIT` (expression_function) | `V=1 N=917 S=keep A=2` |
| REQ1775 | `STRFIND` (expression_function) | `V=2 N=917 S=keep A=2` |
| REQ1780 | `STRFINDU` (expression_function) | `V=2 N=917 S=keep A=2` |
| REQ1785 | `STRCOUNT` (expression_function) | `V=2 N=917 S=keep A=2` |
| REQ1790 | `TOSTR` (expression_function) | `V=73 N=917 S=keep A=1` |
| REQ1795 | `TOINT` (expression_function) | `V=73 N=917 S=keep A=1` |
| REQ1800 | `TOUPPER` (expression_function) | `V=ABC N=917 S=keep A=1` |
| REQ1805 | `TOLOWER` (expression_function) | `V=abc N=917 S=keep A=1` |
| REQ1845 | `ISNUMERIC` (expression_function) | `V=1 N=917 S=keep A=1` |
| REQ2370 | `MIN` (method_as_command) | `V=-3 N=-3 S=keep A=2` |
| REQ2375 | `MAX` (method_as_command) | `V=7 N=7 S=keep A=2` |
| REQ2380 | `ABS` (method_as_command) | `V=7 N=7 S=keep A=1` |
| REQ2385 | `SQRT` (method_as_command) | `V=5 N=5 S=keep A=1` |
| REQ2390 | `CBRT` (method_as_command) | `V=3 N=3 S=keep A=1` |
| REQ2395 | `LOG` (method_as_command) | `V=0 N=0 S=keep A=1` |
| REQ2400 | `LOG10` (method_as_command) | `V=2 N=2 S=keep A=1` |
| REQ2405 | `EXPONENT` (method_as_command) | `V=1 N=1 S=keep A=1` |
| REQ2410 | `SIGN` (method_as_command) | `V=-1 N=-1 S=keep A=1` |
| REQ2475 | `GETBIT` (method_as_command) | `V=1 N=1 S=keep A=2` |
| REQ2550 | `STRFIND` (method_as_command) | `V=2 N=2 S=keep A=2` |
| REQ2555 | `STRFINDU` (method_as_command) | `V=2 N=2 S=keep A=2` |
| REQ2560 | `STRCOUNT` (method_as_command) | `V=2 N=2 S=keep A=2` |
| REQ2565 | `TOSTR` (method_as_command) | `V=73 N=917 S=73 A=1` |
| REQ2570 | `TOINT` (method_as_command) | `V=73 N=73 S=keep A=1` |
| REQ2575 | `TOUPPER` (method_as_command) | `V=ABC N=917 S=ABC A=1` |
| REQ2580 | `TOLOWER` (method_as_command) | `V=abc N=917 S=abc A=1` |
| REQ2620 | `ISNUMERIC` (method_as_command) | `V=1 N=1 S=keep A=1` |

From the extracted survey root, run `python -B evidence/method-result-sentinels/verify_saved_method_results.py` to verify the saved inputs and observations.

Append `--replay <3.0.0.pyz> <3.1.0.dev1.pyz>` to rerun both batches with the two pinned builds. The verifier checks the exit codes and both decoded streams, allowing platform line endings. On Windows, append `--native PATH_TO_EMUERA_EXE --lock-dir SHARED_LOCK_DIRECTORY` to replay Native in an isolated desktop with the bundled harness and check the full log bytes. Repeat `--lock-dir` for any additional shared lock directory. Engine SHA-256 values are in index.json.

## Raw logs, inputs and engine hashes

- [JSON](index.json)
- [basic/inputs/ERB/MAIN.ERB](<basic/inputs/ERB/MAIN.ERB>)
- [basic/inputs/emuera.config](<basic/inputs/emuera.config>)
- [basic/native/emuera.log](<basic/native/emuera.log>)
- [basic/3.0.0/stdout.bin](<basic/3.0.0/stdout.bin>)
- [basic/3.0.0/stderr.bin](<basic/3.0.0/stderr.bin>)
- [basic/3.1.0.dev1/stdout.bin](<basic/3.1.0.dev1/stdout.bin>)
- [basic/3.1.0.dev1/stderr.bin](<basic/3.1.0.dev1/stderr.bin>)
- [extended/inputs/ERB/MAIN.ERB](<extended/inputs/ERB/MAIN.ERB>)
- [extended/inputs/emuera.config](<extended/inputs/emuera.config>)
- [extended/native/emuera.log](<extended/native/emuera.log>)
- [extended/3.0.0/stdout.bin](<extended/3.0.0/stdout.bin>)
- [extended/3.0.0/stderr.bin](<extended/3.0.0/stderr.bin>)
- [extended/3.1.0.dev1/stdout.bin](<extended/3.1.0.dev1/stdout.bin>)
- [extended/3.1.0.dev1/stderr.bin](<extended/3.1.0.dev1/stderr.bin>)
