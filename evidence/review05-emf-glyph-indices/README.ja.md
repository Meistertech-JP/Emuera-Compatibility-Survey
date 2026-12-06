# EMFのグリフ番号指定

[English](README.md)

本家Emuera 1.824+v24では、Arialを使うEMFの文字指定とグリフ番号指定が、描画結果まで一致しました。フォントの範囲外の番号はグリフ0と同じ描画になります。[試験入力](fixture.zip) · [本家の結果](native.json)

PyEmuera 3.2.0の `58a6fb0` では、4条件ともWindowsのCPython・PyPyで全画素が本家と一致しました。Linuxで使ったNoto Sans CJK JPではAとBの番号がArialと異なります。Linuxの対照では代替フォントに対応する番号と文字指定で同じ描画になることを確認しました。元の4条件の比較では、戻り値、寸法、指定色での描画、範囲外番号とグリフ0の同一性を照合しています。[比較記録と各環境の原票](readbacks.zip) · [記録のSHA-256](summary.json)
