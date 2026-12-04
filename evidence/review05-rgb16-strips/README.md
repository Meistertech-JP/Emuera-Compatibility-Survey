# Short RGB16 TIFF strips

[日本語](#rgb16-tiffの短いストリップ)

Emuera 1.824+v24 accepts an uncompressed RGB16 TIFF whose strip ends early. In the recorded single-strip examples every loaded pixel is opaque black. With two strips, a short strip is black and the complete strip retains its colors. A single empty strip at EOF fails to load. A complete raster with an understated or zero byte count still loads. The results cover both TIFF byte orders. [22 inputs](controls.zip) · [Original Emuera output](controls-native.bin)

The original 16×16 image that prompted the correction is case 4 of the six-image fixture. Emuera loads it successfully and returns `FF000000` from all 256 calls to `GGETCOLOR`. On Windows, PyEmuera commit `5b2bcf380ef1a4ee8b790f365841367d60e667b6` reproduced the full output under CPython and PyPy with the default and portable graphics paths. [Original fixture](packed.zip) · [Six-image output](packed-native.bin) · [Case numbers and image hashes](inputs.json)

In the Alpine Linux guest, CPython 3.14.10 and PyPy 8.1.1 also matched all 28 load results and all 1,276 sampled pixels. Both used the same zipapp as the Windows runs. The guest captured each ERB output line for the [strip controls under CPython](controls-linux-cpython.json) and [under PyPy](controls-linux-pypy.json).

## RGB16 TIFFの短いストリップ

非圧縮RGB16 TIFFで、画像を格納するストリップのデータが途中で切れた場合を調べました。本家Emuera 1.824+v24は、単一ストリップの実測例を読み込み、全画素に不透明な黒を返しました。2本のうち片方が短い場合は、そのストリップだけが黒になり、完全なストリップには色が残りました。単一ストリップで画像データが空なら読み込みに失敗します。宣言バイト数が実際より少ない場合やゼロでも、完全な画像データが残っていれば読み込めました。これらをリトルエンディアン、ビッグエンディアンの両方で確認しました。[22入力のfixture](controls.zip)・[本家の全画素出力](controls-native.bin)

修正のきっかけとなった16×16画像は、6画像のfixtureのケース4です。本家では読み込みに成功し、全256画素の `GGETCOLOR` が `FF000000` を返します。上記のPyEmueraコミットでも、WindowsのCPython・PyPyそれぞれの既定経路とポータブル経路で全出力が一致しました。[元のfixture](packed.zip)・[6画像の本家出力](packed-native.bin)・[ケース番号と画像のSHA-256](inputs.json)

Alpine Linuxでも同じpyzを使い、CPython 3.14.10とPyPy 8.1.1の双方で、28入力の読み込み結果と全1,276画素が本家に一致しました。各条件でERBが出力した値を確認できます。[CPythonの22条件](controls-linux-cpython.json)・[PyPyの22条件](controls-linux-pypy.json)
