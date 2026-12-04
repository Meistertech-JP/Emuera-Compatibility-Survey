# JPEG vertical chroma subsampling

PyEmuera commit `7b96787289a7c8bd121453640e943738355d914c` uses the pixel
column to break ties when vertically interpolating chroma. In four synthetic
65 × 37 JPEGs, the earlier portable decoder differed at 85 pixels.
The updated decoder matches Emuera's load status, dimensions and all 9,620
`GGETCOLOR` values on Windows CPython, Alpine Linux CPython and Alpine Linux
PyPy. The direct Windows and portable decoders also matched the Emuera pixels
for these inputs.

[Inputs](fixture.zip) · [Emuera output log](native.bin) ·
[Emuera receipt and hashes](native.json) · [Windows CPython](windows_cpython.json) ·
[Linux CPython](linux_cpython.json) · [Linux PyPy](linux_pypy.json)

The tested PyEmuera zipapp SHA-256 is
`fedeb5b06e7d529625cd3871e6caf62b22e0dd096fa7c192f9a61b6e5aad60ad`.
The Emuera 1.824+v24 executable SHA-256 is
`14cf28c137c6b76396c4d02fcb23ba6a31132301ce1fe0fcbab8c9f1c29d8964`.
The JPEG inputs use DC-only coefficient blocks to isolate color interpolation.
The results cover this interpolation condition. Other JPEG coefficients, color
spaces and GUI composition are separate conditions.

## JPEGの垂直方向の色差補間

PyEmueraの上記コミットでは、垂直補間でちょうど半端になる色差値を、
画素の列に応じて丸めます。65×37の合成JPEG4点で、修正前のポータブル版は
85画素に差がありました。修正後は、WindowsのCPythonとAlpine Linuxの
CPython・PyPyで、読み込み結果、寸法、`GGETCOLOR` の全9,620画素が
本家と一致しました。同じ入力でWindowsネイティブとポータブルの
各デコーダーを直接呼び出した結果も本家と一致しました。

[入力](fixture.zip) · [本家ログ](native.bin) · [本家の実行記録とハッシュ](native.json) ·
[Windows CPython](windows_cpython.json) · [Linux CPython](linux_cpython.json) ·
[Linux PyPy](linux_pypy.json)

入力JPEGは、色差補間だけを調べるためDC係数だけを使っています。
ここで確認したのはこの補間条件です。別の係数、色空間、GUI上の合成は別の検証条件です。

## Replay / 再生

Place the tested `PyEmuera.pyz`, `fixture.zip` and `native.bin` in a new
`run/input/` directory. Set `PYTHONPATH` to the tested product commit's
`tests/` directory, which supplies the JSONL v2 test client.

新規の `run/input/` に検証対象の `PyEmuera.pyz`、`fixture.zip`、
`native.bin` を置きます。JSONL v2の試験クライアントを読み込むため、
対象製品コミットの `tests/` を `PYTHONPATH` に指定します。

```console
python -B evidence/review05-tiff-canvas/replay.py run result.json --family JPEG
```

The [replay tool](../review05-tiff-canvas/replay.py) compares each pixel value
in sequence. The SHA-256 values in the observations use four bytes per pixel
in ARGB order, from left to right and top to bottom.

[再生ツール](../review05-tiff-canvas/replay.py)は画素を順番に一つずつ照合します。
観測結果のSHA-256は、左上から行順に並べた1画素4バイトのARGB値を対象にしています。
