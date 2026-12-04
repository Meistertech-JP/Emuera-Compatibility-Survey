# STRDATA block readback

The default replay binds these 12 cases to the Native Emuera logs of the original
`single`, `list` and `seeded` fixtures. It checks the selected text, length, helper
order, and completion. Windows and Linux each replayed those three inputs once.
The complete resulting log for each input matches its corresponding Native log.
The observations cover the use of DATA, DATAFORM, DATALIST, ENDDATA and ENDLIST
inside STRDATA blocks. The stored log does not establish natural Native exit.

## STRDATAブロックの読み戻し

12ケースを、元の `single`・`list`・`seeded` の入力と保存済みの本家ログに結び付けました。
選ばれた文字列と長さ、補助関数の呼出順、完了行を照合しました。3つの入力をWindowsとLinuxで
それぞれ1回ずつ実行し、出力ログ全体が本家と原バイト一致しました。
DATA・DATAFORM・DATALIST・ENDDATA・ENDLISTはSTRDATAブロック内の動きを観測しています。
本家の自然終了はこのログでは確認していません。
