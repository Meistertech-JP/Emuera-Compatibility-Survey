# EMFをビットマップへ読み込むときのフレーム位置

[English](README.md)

Emuera 1.824+v24で、`GCREATEFROMFILE` の戻り値、寸法、`GGETCOLOR` の画素値を記録しました。1/32画素境界、幅の異なるフレーム、負の原点、縦軸、1画素幅を含む10条件です。9画像の485画素と1件の読み込み拒否が、WindowsとLinuxのCPython・PyPyで一致しました。Linuxのポータブル経路で以前95画素が異なった19×5画像も全画素一致しました。

両OSのTkウィンドウで、読み込めた9画像と選択値の受け渡しを確認しました。剪断された多角形を使う別の入力は、Linuxのポータブル経路に1画素の差が残っています。

- [入力一式](new-native-fixture.zip)
- [本家の観測値](new-native-native.json)
- [比較の集計・SHA-256](summary.json)
- [実行ログ・照合票・GUI確認](readbacks.zip)
