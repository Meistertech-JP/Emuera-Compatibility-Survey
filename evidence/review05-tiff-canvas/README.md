# TIFF import into graphics bitmaps

These synthetic fixtures exercise `GCREATEFROMFILE`, dimensions and every `GGETCOLOR` value.
The compared build is PyEmuera commit `fe6f8ae2d14cbf42fab1b6daa54814785c6ae907`.
The zipapp SHA-256 is `89ba5221305e5e56f18c1d1d0460829f6cb6afcbc52705a8aa0f172a7532831e`.
The Emuera 1.824+v24 executable SHA-256 is `14cf28c137c6b76396c4d02fcb23ba6a31132301ce1fe0fcbab8c9f1c29d8964`.

`native-alpha8` covers ExtraSamples absent, 0, 1, and 2 in two encodings.
`native-associated-alpha` covers all 256 alpha levels in both byte orders.
Windows CPython, Linux CPython and Linux PyPy match the saved Emuera result for all 636
pixels in these two fixtures. The same build matches the 1,536 retained Gray16 and RGB16 pixels.
The scope is off-screen ERB readback. The fixture does not compare sprite placement or other TIFF encodings.

In the preserved `src1824+v24`, `Creator.Method.cs` lines 3357–3369 load the bitmap and call
`GCreateFromF`. `GraphicsImage.cs` lines 76–88 combine the source with a newly allocated ARGB
bitmap using `DrawImage`, and lines 443–451 read a pixel from that destination.

## TIFFの描画用ビットマップへの読み込み

合成したテスト画像を使い、`GCREATEFROMFILE` の結果、寸法、`GGETCOLOR` の全画素を照合しました。
`native-alpha8` は ExtraSamples の指定なし・0・1・2 を2種類のエンコードで確認し、
`native-associated-alpha` は2種類のバイト順で256段階すべてのアルファ値を確認しました。
WindowsのCPythonとLinuxのCPython・PyPyで636画素すべてが本家と一致しました。
同じpyzで、既存のGray16・RGB16の1,536画素も本家と一致しました。
観測対象はERBから読み取る描画用ビットマップです。スプライトの配置や上記以外のTIFF形式は別条件です。

本家 `src1824+v24` の `Creator.Method.cs` 3357〜3369行で画像を取得し、
`GraphicsImage.cs` 76〜88行で新規ARGBビットマップへ `DrawImage` しています。
同ファイル443〜451行ではコピー先から画素を取得しています。

## Replay / 再生

Place the verified engine at `run/input/PyEmuera.pyz`, one included fixture ZIP at
`run/input/fixture.zip`, and its matching `-native.bin` at `run/input/native.bin`.
Use a fresh run path for each fixture. Put the product commit's
`tests/test_jsonl_v2_process.py` on `PYTHONPATH` for the shared JSONL test client.

照合済みpyzを `run/input/PyEmuera.pyz` に、対象のfixture ZIPを `run/input/fixture.zip` に、
対応する `-native.bin` を `run/input/native.bin` に置きます。fixtureごとに新しい作業先を使います。
JSONLの試験クライアントとして、上記製品コミットの `tests/test_jsonl_v2_process.py` がある
ディレクトリーを `PYTHONPATH` に指定します。

```console
python -B replay.py run result.json
```
