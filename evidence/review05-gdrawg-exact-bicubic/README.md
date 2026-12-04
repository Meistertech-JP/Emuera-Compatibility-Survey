# GDRAWGの固定小数点境界

同じ合成画像を Emuera 1.824+v24 と PyEmuera 3.2.0 で描きました。15→16の拡大を左クリップなしと1画素クリップありで実行し、13→2の縮小も確認しました。GDRAWGの戻り値は各1でした。GGETCOLORで読み出した68画素は、修正前のポータブル実装で66画素が本家と異なり、修正後のWindows GDI+とポータブル実装では全画素が本家と一致しました。

本家の [GraphicsImage.cs](../../reference/native-source/Content__GraphicsImage.cs.html#L62) は描画面作成後に Half と Bicubic を指定します。これらの条件では、16.16で厳密に表せる水平増分を整数のまま保存すると、本家と同じ1/64画素の位相が得られました。ここで確認したのは3条件です。任意の描画位置や反転での一致を示す試験ではありません。

- [元のERB](game/ERB/SCALE.ERB) と [設定](game/emuera.config)
- [本家の自動ログ](native-outputlog.bin) と [採取情報](native.json)
- [修正前のポータブル経路](previous-portable.json)、[Windows GDI+](windows.json)、[修正後のポータブル経路](windows-portable.json)

## Fixed-point boundaries in GDRAWG

We drew the same synthetic images in Emuera 1.824+v24 and PyEmuera 3.2.0. The fixture enlarges 15 pixels to 16, with and without one pixel of left clipping, then shrinks 13 pixels to 2. Each GDRAWG call returned 1. The old portable implementation differed in 66 of the 68 pixels read using GGETCOLOR. Windows GDI+ and the corrected portable implementation both matched Emuera at every sampled pixel.

Native [GraphicsImage.cs](../../reference/native-source/Content__GraphicsImage.cs.html#L62) sets Half and Bicubic after creating the drawing surface. For these inputs, preserving exactly representable 16.16 horizontal increments reproduced Emuera's 1/64-pixel phases. The three conditions cover those increments and the specified clip. Other positions and reflections require their own observations.

To replay the fixture, copy [the game directory](game/) into an empty working directory, create an empty CSV directory there, and run:

```console
python -B replay_checked.py /path/to/PyEmuera.pyz /path/to/game result.json --portable
```

On Windows, omit `--portable` for the GDI+ path. The script enables graphics in the zipapp's VM and records the returned pixel integers. Use a fresh copy for Emuera's automatic output log.
