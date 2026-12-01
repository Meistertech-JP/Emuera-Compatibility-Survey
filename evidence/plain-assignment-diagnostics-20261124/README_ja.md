# PLAINASSIGN 5件の公開用証拠

## 対象と結果

PLAINASSIGN_NUM、PLAINASSIGN_STR、PLAINASSIGN_ALIAS、PLAINASSIGN_TOKENNUM、PLAINASSIGN_TOKENSTRの5登録を収録しています。5件は別々の5実行ではなく、同一のPLAINASSIGN01 fixtureと比較票に結び付いた登録です。本家Emueraは同条件で2回、公開PyEmuera 3.0.0は1回実行されています。

7つの観測行すべてで、右辺ヘルパーと左辺添字ヘルパーは各1回呼ばれ、ORDER=21でした。これは右辺側が先、添字側が後の評価順を示します。全行でCOUNT=2、DONEまでの出力が残り、隣接する数値99と文字列OTHERも維持されています。数値代入行は6、文字列行はWORDまたは空文字を記録し、両エンジンの3つのemuera.logはUTF-16 BOM込みの原バイトで一致しました。

各登録が対応する観測行はcases.jsonに示しています。PLAINASSIGN_TOKENNUMとPLAINASSIGN_TOKENSTRが示すのは、このfixtureにおける代入位置のトークン使用です。式内で自由に使える二項演算子であることまでは示しません。

## 診断と確認限界

PyEmueraのverified.stderr.binはBOMなしのraw bytesのまま保存しています。バイト列のASCII識別子から、==に関する警告記録はERBの16行目と40行目の2件、別にOUTPUTLOGの警告記録が1件確認できます。BOMのないstderrをUTF-16として誤読していません。本家GUI上の警告文は記録されていないため、警告がなかったとは判断せず、警告表示の両者同等性も結論しません。

本家のrunner記録では5秒後もプロセスが動作中で、runnerによる終了処理が記録されています。自然終了と終了コードは未観測です。公開PyEmuera側の記録は終了コード0で、実行前後のpyzハッシュが一致しています。

ケース票にはCSVが空だったと記録されていますが、CSVフォルダーを列挙した独立証拠は保存されていません。その他の未試験範囲はcases.jsonとverification.jsonに記録しています。読者向けの既存抜粋欄は5件とも空でしたが、ここではcase-evidenceで参照される33原ファイルを凍結7zから復元し、すべてSHA-256とサイズで照合しました。

## ファイル

- cases.json: 5登録、7観測、入力fixture、観測出力、日英要約。
- verification.json: 凍結原票との照合結果、原票33件のSHA/サイズ、公開資材一覧と未確認点。
- inputs/: 元のERB fixtureとemuera.config。
- comparison/: 元のCOMPARISON.json、conditions.json、日本語ケースレビュー。
- logs/: 3つのraw emuera.log、公開側のraw stdout/stderr、OUTPUTLOGの保存結果。

端末固有の絶対パスやPIDを含むrunner記録、実行用バイナリ、runnerスクリプトは公開資材に複製せず、原票の相対パス・SHA-256と必要な実行状態だけをverification.jsonへ記録しています。添付ログは変換せず原バイトで保存しています。
