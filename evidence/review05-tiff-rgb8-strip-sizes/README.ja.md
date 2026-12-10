# 非圧縮RGB8 TIFFのストリップ

[English](README.md)

本家Emuera 1.824+v24の `GCREATEFROMFILE` と `GGETCOLOR` を13条件で観測しました。10条件は読み込みに成功し、3条件は戻り値0でした。1,168画素を採取し、読み込みに成功した10画像をWindowsとAlpine LinuxのCPython・PyPyで実Tkに表示しました。4環境とも本家の原ログと原バイトで一致しています。

単一ストリップでは画像寸法に沿って読み込み、複数ストリップで不足した領域は不透明な黒になります。範囲外オフセットは読み込み失敗です。直前のポータブル版は13条件中9条件で戻り値または画素が異なりました。本家は完了マーカーの出力後に隔離デスクトップの実行器で終了させました。

[ERBと入力画像](fixture.zip) · [照合索引](summary.json) · [原票](readbacks.zip)

ERBの再生には、新しい `run/input/` に `fixture.zip`、対象の `PyEmuera.pyz`、
`readbacks.zip` 内の `native/outputlog.bin` を置きます。ログの名前を
`native.bin` に変更し、対象のPyEmueraソースの `tests/` を `PYTHONPATH`
に指定します。Surveyのルートで既存のTIFF再生ツールを実行します。

```console
python -B evidence/review05-tiff-canvas/replay.py run result.json --family TIFF
```
