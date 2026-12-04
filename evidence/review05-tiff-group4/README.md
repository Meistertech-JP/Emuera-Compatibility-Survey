# TIFF Group 4 pixel readback

The fixtures compare `GCREATEFROMFILE`, image dimensions, and every
`GGETCOLOR` value with Emuera 1.824+v24. Windows and Alpine Linux, each
using CPython and PyPy, matched all **55 conditions and 2,079 pixels**.
The [condition records](conditions.json) identify each input by SHA-256
and link the observations to the tested engine and interpreter.

| Fixture | Conditions | Pixels |
| --- | ---: | ---: |
| [Complete rows](native-g4/fixture.zip) | 9 | 571 |
| [Trailing data after complete rows](native-g4-envelope/fixture.zip) | 4 | 52 |
| [Damaged rows and strip recovery](native-g4-damaged-rows/fixture.zip) | 42 | 1,456 |

The first fixture varies byte order, FillOrder, photometric interpretation,
strips and tiles. The second includes a missing or incomplete end marker
and nonzero trailing bits after all declared rows. The third checks
damaged first and later rows, and continuation at a subsequent strip.
Emuera retains the completed rows and leaves sample 1 in the undecodable
portion of that strip. A forward vertical run beyond the right edge reaches
the edge in the observed conditions.

Tested PyEmuera commit `8d710be2cdf34ca9383b8a44eaeda5a28b199d45`.
Zipapp SHA-256 `2e620cf2ca483269ae36d5a005b7fb607eab02211b977d15ba1b7730c08cf69c`.

## TIFF Group 4の画素読み戻し

`GCREATEFROMFILE` の戻り値、画像寸法、`GGETCOLOR` で得る全画素を、
Emuera 1.824+v24と照合しました。Windows・Alpine LinuxのCPython・PyPyすべてで
**55条件・2,079画素**が本家と一致しました。
[条件と実行記録](conditions.json)から各入力のSHA-256と照合した処理系を確認できます。

完成行のfixtureではバイト順、FillOrder、PhotometricInterpretation、ストリップ、
タイルを切り替えました。末尾データのfixtureでは全行を復号した後の終了符号がない場合、
途中で切れている場合、非ゼロのビットが続く場合を確認しました。破損行のfixtureでは
先頭や途中の行が壊れた場合と、次のストリップからの復帰を確認しました。本家は完成行を
保持し、同じストリップの復号できない部分にはサンプル値1が残ります。
今回確認した右方向の垂直ランは、行の右端を越える指定でも右端まで出力しました。

## Replay / 再生

For each fixture, place its `fixture.zip`, the verified `PyEmuera.pyz`
and the corresponding Native log in a fresh `run/input/` directory.
Name the log `native.bin`. Use
[`native-selection.bin`](native-g4-envelope/native-selection.bin) with the
trailing-data fixture and `native-original.bin` with the other two fixtures.
The four selected results and the completion marker come from the
[original log](native-g4-envelope/native-original.bin).

各fixtureの `fixture.zip`、照合対象の `PyEmuera.pyz`、対応する本家ログを
新規の `run/input/` に置きます。本家ログのファイル名は `native.bin` です。
末尾データのfixtureには[選択済みログ](native-g4-envelope/native-selection.bin)を使います。
このログは、[原票](native-g4-envelope/native-original.bin)から4条件と完了行を抜き出したものです。
ほかの2つのfixtureには、それぞれの `native-original.bin` を使います。

Set `PYTHONPATH` to the tested product commit's `tests/` directory for the
JSONL v2 test client. JSONL v2 supplies input and captures the ERB readback.

実行には、対象コミットの `tests/` を `PYTHONPATH` に指定します。
JSONL v2は試験入力とERBの画素読み戻しに使っています。

```console
python -B evidence/review05-tiff-canvas/replay.py run result.json
```
