# EMFの変換を伴う実線ペン

[English](README.md)

本家Emuera 1.824+v24で、変換により装置座標上で楕円または細線になるペンを使った10画像を読み込みました。矩形、幅や高さがゼロの矩形、点、直線、折れ線、多角形を含みます。`GCREATEFROMFILE`の戻り値1、寸法25×17、`GGETCOLOR`の4,250画素を記録しました。[ERBと画像](fixture.zip)・[条件と原票](summary.json)

PyEmuera `0d22fcfc`では、WindowsとAlpine LinuxのCPython・PyPyで、本家の実行ログと原バイトで一致しました。実Tkウィンドウへの表示、転送RGBA、参照GUIの入力処理からERBが整数23を受け取ることを確認しました。[各環境の原票](readbacks.zip)

Windows GDI+による直接描画との照合では、幅2〜6を使う1,000条件が一致しました。この比較は指定した形状・変換・実線ペンを対象とします。
