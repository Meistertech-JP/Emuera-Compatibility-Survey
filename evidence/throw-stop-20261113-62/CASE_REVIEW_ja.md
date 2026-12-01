# THROW の停止位置比較（THROW01）

2026-11-13。Native Emuera1824+v24と公開PyEmuera 3.0.0 pyzを、同一ERBで比較した。

## 条件と結果

ERBはBEFORE_THROWを表示し、THROW "THROW_MARKER"を実行した後にAFTER_THROWを表示する。Nativeのエラー画面とPy標準出力の両方でBEFORE_THROWを確認し、AFTER_THROWは確認されなかった。どちらもERB 3行目のTHROWで停止し、診断内容にTHROW_MARKERを含む。

ただし診断形式は異なる。本家は「THROWが発生しました」と内容をGUIに表示し、PyEmueraは終了コード1とE_SCRIPTを標準エラーへ出す。よって結果は診断表示の差を含むdifferent_scoped。停止位置と先行出力の観測は一致する。

## 本家ソースとの対応

V24_THROW_source.txtは保存済みEmuera1824+v24の登録・実行・エラー処理を抜粋している。THROWはFORM_STR_NULLABLE引数として登録され、実行時は引数文字列をCodeEEとして投げる。本家はTHROW位置と例外内容をエラー画面へ出す。

## 範囲外

文字列引数1件を@SYSTEM_TITLEから実行した範囲のみ。式引数、空引数、入れ子、外部のエラー画面操作後の継続は確認していない。Nativeエラー画面は観測用クロップだけを保持し、隔離ハーネスで閉じた。製品コードに変更なし。
