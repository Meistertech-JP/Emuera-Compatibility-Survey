# JPEG load and pixel readback

[Seventeen synthetic inputs](fixture.zip) exercise `GCREATEFROMFILE`,
`GWIDTH`, `GHEIGHT` and `GGETCOLOR`. The [Native log](native.bin) records
Emuera 1.824+v24's load result and every reported pixel. Both Windows
interpreters matched all 17 conditions. Both Alpine Linux interpreters
matched 16. CMYK load and dimensions matched, but all 256 pixels of the
CMYK fixture differed on Linux. The broken JPEG was rejected in all runs.

Later runs of the portable decoder on Windows and Linux matched all 256 pixels of the same CMYK image. The source image hash and the pixel hash derived from this Native log identify the observation. [CMYK follow-up](cmyk-followup.json) · [Three independent CMYK and YCCK images](../review05-cmyk-jpeg/README.md)

The set includes baseline and progressive formation, gray and YCbCr
components, chroma subsampling, a metadata-bearing image, and small
inputs around the IDCT and color rounding thresholds.
[Conditions and SHA-256 values](conditions.json) identify the tested
zipapp, fixture and capture digests. The PyEmuera source commit was
`9f75bf0924440f78bb5c3fae99b7804bd8457550`.

## JPEGの読込と画素読み戻し

[17件の合成入力](fixture.zip)で、読み込みの戻り値、画像寸法、
`GGETCOLOR`で取得した全画素を[本家ログ](native.bin)と照合しました。
WindowsではCPython・PyPyとも17件、Alpine Linuxでは両処理系とも16件で一致しました。
CMYKは読み込みと寸法が一致しましたが、Linuxでは256画素すべてが異なりました。
破損JPEGは全環境で読み込みに失敗しました。

後続のWindows・Linuxでのポータブル復号では、同じCMYK画像の256画素がすべて本家と一致しました。画像のSHA-256と、上記の本家ログから復元した画素のSHA-256を照合できます。[元画像の再照合](cmyk-followup.json)・[独立したCMYK・YCCK画像3枚の観測](../review05-cmyk-jpeg/README.md)

基準・プログレッシブJPEG、グレースケールとYCbCr、色差サブサンプリング、
メタデータ付き画像、IDCTと色変換の丸め境界を調べています。
[条件とSHA-256](conditions.json)に比較対象の実行物、入力、採取結果を記録しました。

## Replay / 再生

Place `fixture.zip`, `native.bin` and the tested `PyEmuera.pyz`
in a fresh `run/input/`. Set `PYTHONPATH` to the tested PyEmuera
source's `tests/` directory to use the JSONL client that captures the
ERB output. The command exits with status 1 when a difference is found
and writes both results to the JSON report.

新しい `run/input/` に `fixture.zip`、`native.bin`、照合する `PyEmuera.pyz`
を置き、対象のPyEmueraソースの `tests/` を `PYTHONPATH` に指定します。
差がある場合は終了コード1を返し、両方の観測値をJSONに記録します。

```console
python -B evidence/review05-tiff-canvas/replay.py run result.json --family JPEG-MATRIX
```
