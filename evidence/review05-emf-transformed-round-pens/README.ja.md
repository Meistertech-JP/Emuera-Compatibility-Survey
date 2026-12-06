# EMFの変換を伴う円形の実線ペン

[English](README.md)

本家Emuera 1.824+v24で6種類のEMFを読み込ませ、`GCREATEFROMFILE`の戻り値1と各画像の寸法25×17を確認しました。分数画素の平行移動や回転などを含み、装置座標上のペンは円形です。`GGETCOLOR`で採取した2,550画素を期待値に使いました。[ERBと画像](fixture.zip)・[原票と対応表](summary.json)

PyEmueraのビルド `d2b51eeb` は、WindowsとAlpine LinuxのCPython・PyPyで本家の観測ログと原バイトで一致しました。全環境で実際のTkウィンドウに6画像を表示し、転送されたRGBAを照合しました。参照GUIの入力処理に整数23を渡し、ERBで受け取った値を確認しました。[各環境の原票](readbacks.zip)

別途、Windows GDI+の直接描画と1,404条件で画素が一致しました。縦横の倍率が異なるなど、装置座標上でペンが楕円になる条件は引き続き別途確認が必要です。
