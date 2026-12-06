# 縦横の倍率が異なるWMFの実線

[English](README.md)

本家Emuera 1.824+v24でWMFを `GCREATEFROMFILE` で読み込み、戻り値、寸法、`GGETCOLOR` の全画素を記録しました。直線3条件と、細いペン・端点が同じ画素に写る直線・折り返す折れ線と多角形の4条件です。実行時の画像、設定、ERB、元ログを収録しています。[直線の入力と結果](line/summary.json) · [境界条件の入力と結果](joins/summary.json)

PyEmuera 3.2.0の `33617ca` では、本家と同じ画像と設定を使い、WindowsとLinuxのCPython・PyPyで7条件を続けて観測しました。各環境で戻り値、寸法、3,222画素が本家の記録と一致しました。[直線の原票](line/readbacks.zip) · [境界条件の原票](joins/readbacks.zip)
