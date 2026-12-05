# WMF・EMFの文字描画

[English](README.md)

Emuera 1.824+v24のWindows環境で、WMF・EMFの9条件を実行しました。実行物を固定し、同じ画像とERBで、WindowsのGDI+経路とAlpine Linuxのポータブル経路を照合しました。両OSの参照GUIではCPythonとPyPyで画像9点を表示し、入力値23で次の画面へ進みました。[条件と環境](summary.json) · [入力ファイル](fixture.zip) · [実行原票](readbacks.zip)

| 観測対象 | 結果 |
|---|---|
| `GCREATEFROMFILE` と `GWIDTH`・`GHEIGHT` | 9条件で本家と同じ戻り値・寸法 |
| `GGETCOLOR` の全画素 | Windows経路で本家と11,862画素が一致 |
| 字形を含まない不透明矩形 | WMF・EMFの3,570画素がWindows、Linuxとも本家と一致 |
| 文字の描画 | 色、クリップ、重ね描き、後続の図形、回転方向、透明・不透明背景を両OSで確認 |
| 日本語 | 実測入力の「日本語」を両OSで描画。Linuxでは環境にあるフォントを使用 |

文字を含む領域の画素は、書体、文字幅、ラスタライズ方式に応じて変わります。原票には両OSの画素値を記録し、互換判定では固定した色・クリップ・描画順・位置関係・背景処理を比較しました。フォントに由来しない差異は実装差として扱います。任意のワールド座標変換やグリフ番号を直接指定する描画は、この9条件の範囲外です。

本家を再観測するときは、`fixture.zip` を検証用作業コピーへ展開し、固定した本家で `ERB/TITLE.ERB` の `OUTPUTLOG` を採取します。参照GUIも比較するには、PyEmueraのソースZIPを展開し、対応するpyzを指定します。`readbacks.zip` から `native/observed.json` を展開してください。

```console
python -I -B replay_metafile_text.py /path/to/source /path/to/PyEmuera.pyz fixture.zip conditions.json native/observed.json replay --gui
```
