# 式・命令の呼び出し後の RESULT と RESULTS

[English](README.en.md)

36要件に対応する本家Emuera1824+v24、PyEmuera 3.0.0、固定3.1.0.dev1候補の追加観測です。各行は正常系の呼び出し1回を示します。Vは戻り値、NはRESULT、SはRESULTS:0、Aは引数を返す補助関数の評価回数です。表には3エンジン共通の観測値を掲載し、元の入力と出力も確認できます。過去の判定は記録時のままです。異常系と引数評価順序は別の観測を要します。

| 要件 | 呼出形式 | 共通の観測値 |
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

展開先のルートで `python -B evidence/method-result-sentinels/verify_saved_method_results.py` を実行すると、保存した入力と観測を照合できます。

`--replay <3.0.0.pyz> <3.1.0.dev1.pyz>` を追加すると、固定した2版で再実行できます。終了コードと標準出力・標準エラーの各行を照合します。改行コードは環境に応じて扱います。Windowsでは `--native PATH_TO_EMUERA_EXE --lock-dir SHARED_LOCK_DIRECTORY` を追加すると、同梱ハーネスが隔離デスクトップで本家を実行し、ログ全体をバイト単位で照合します。共有ロック用のフォルダーが複数ある場合は `--lock-dir` を繰り返し指定します。各エンジンのSHA-256は index.json にあります。

## 原ログ・入力・エンジンのハッシュ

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
