# JPEG圧縮TIFFとCMYK TIFFの比較

Emuera 1.824+v24とPyEmuera 3.2.0候補で、16×16画素のJPEG圧縮TIFFと非圧縮CMYK TIFFを読み込みました。本家、WindowsのCPythonとPyPy、Alpine LinuxのCPythonとPyPyで、`GCREATEFROMFILE` の戻り値1、寸法、`GGETCOLOR` の計512画素が一致しました。5実行の保存ログは同一バイトです。

WindowsではGDI+、Linuxではポータブルデコーダーを使いました。旧ポータブル経路はJPEG圧縮TIFFを拒否し、CMYK TIFFは256画素すべてに差がありました。本家は隔離デスクトップで実行し、最終マーカーまでのログを保存しました。

- [元の試験入力とERB](fixture.zip)
- [保存ログ](outputlog.bin)
- [画素・環境・SHA-256の照合記録](observations.json)

照合記録にある製品候補のpyzと、そのソースZIPを展開した `tests` を使って再生できます。最後の引数は新しい結果ディレクトリーです。

```console
python -I -B replay_tiff_jsonl.py PyEmuera.pyz fixture.zip /path/to/source/tests tiff-replay
```
