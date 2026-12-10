# 剪断したEMF多角形の輪郭

[English](README.md)

幅1の実現ペンで描く剪断多角形を、Emuera 1.824+v24の `GCREATEFROMFILE` と `GGETCOLOR` で観測しました。以前差が出た21×21画素の画像、向きや反転を変えた剪断、細い軸や円に近い回転を含む7画像・7,569画素が、WindowsとLinuxのCPython・PyPyで一致しました。実Tkウィンドウで同じ7画像を読み込み、画像ボタンで選んだ値23をエンジンが受理しました。以前の5画像も同じ入力で再照合し、4環境で全画素が一致しました。

追加のGDI+直接診断3,397条件では、原バイト一致が2,405件から2,562件に増え、差分画素が増えた条件はありませんでした。当時の残差は835条件です。この診断には、細いペン軸、斜めの支持点、広いペン、輪郭の結合部を含みます。その後の再照合では、同じ3群（97、1,500、1,800条件）がWindowsとLinuxのポータブル経路でGDI+と一致しました。[後続の比較結果](../review05-emf-half-pixel-stroke/README.ja.md)

- [剪断の入力](shears-fixture.zip)・[本家の観測値](shears-native.json)
- [対照の入力](controls-fixture.zip)・[本家の観測値](controls-native.json)
- [比較の集計・SHA-256](summary.json)・[実行原票とビルド記録](readbacks.zip)
