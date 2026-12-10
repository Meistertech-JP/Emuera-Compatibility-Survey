# EMFをビットマップへ読み込むときのフレーム位置

[English](README.md)

Emuera 1.824+v24で、`GCREATEFROMFILE` の戻り値、寸法、`GGETCOLOR` の画素値を記録しました。1/32画素境界、幅の異なるフレーム、負の原点、縦軸、1画素幅を含む10条件です。9画像の485画素と1件の読み込み拒否が、WindowsとLinuxのCPython・PyPyで一致しました。Linuxのポータブル経路で以前95画素が異なった19×5画像も全画素一致しました。

両OSのTkウィンドウで、読み込めた9画像と選択値の受け渡しを確認しました。当時Linuxのポータブル経路で1画素の差があった剪断多角形は、後に同じ入力で本家の全画素と一致しました。[剪断多角形の本家観測と再照合](../review05-emf-polygon-outline/README.ja.md)

試験には、記録した製品コミットのソースから再生成した `PyEmuera.pyz` を使いました。コミットに保管されている既存pyzと、今回の試験用pyzには別のSHA-256があります。ビルド手順、ソースの照合範囲、各配布ZIPのSHA-256をビルド記録で確認できます。

- [入力一式](new-native-fixture.zip)
- [本家の観測値](new-native-native.json)
- [比較の集計・SHA-256](summary.json)
- [製品コミットからのビルド記録](build-origin.json)
- [実行ログ・照合票・GUI確認](readbacks.zip)
