# 不正添字で停止する数値代入の評価順 / Evaluation order at an invalid assignment index

## 日本語

元のERB、ヘッダー、設定ファイルを同じバイト列で本家 Emuera 1.824+v24 に読み込ませた。エラー時に自動保存されたログは、右辺の `ZZL()`、添字の `ZZIDX()` の順で各1回の副作用を記録し、`REVIEW.ERB` 14行目で添字2の範囲外エラーを報告した。後続の出力は現れなかった。[本家ログ](native-outputlog.bin)・[観測原票](receipt.json)

先に保存された同一入力の本家デバッガー原票と、Windows・LinuxのPyEmueraによる実行では、代入先の2要素が0のまま、カウンター `A=2, B=1`、ほかの番兵値も一致した。両OSのログに同じ順で `EVENT LEFT` と `EVENT INDEX` が記録されている。[本家の停止時点の値](../native.json)・[Windows](../windows.json)・[Linux](../linux.json)

## English

Native Emuera 1.824+v24 loaded the archived ERB, header, and configuration byte for byte. Its automatic error log recorded `ZZL()` on the right-hand side, then the `ZZIDX()` subscript, each with one observed effect. It stopped on line 14 of `REVIEW.ERB` with an out-of-range index of 2. The following output was absent. [Native log](native-outputlog.bin) · [Receipt](receipt.json)

The earlier Native debugger and Windows and Linux PyEmuera runs used the same input. At the stop, the two destination elements remained 0 and the other sampled values, including `A=2, B=1`, agreed. Both PyEmuera hosts recorded `EVENT LEFT` followed by `EVENT INDEX`. [Native debugger readback](../native.json) · [Windows](../windows.json) · [Linux](../linux.json)
