# PRINTNORMAL240 当時の起動条件

[ケース別記録](index.json)・[固定入力による後続比較](../printnormal240-fixed-native/README.md)

凍結した調査原票から本家2走と公開PyEmuera 3.0.0の起動記録を確認しました。どの実行も同じERBと設定のSHA-256を記録していました。本家各走には8回の待機とReturnの前後のマーカーがあり、公開PyEmueraには空行8行が渡されました。本家2走と公開版のエクスポート済み履歴は原バイト一致です。ケース別記録は元の6ケースそれぞれの行番号、状態、HTML文字列、原ログのSHA-256を示します。個別のデスクトップ操作原票は凍結元に保全しています。本家の自然終了、タイミングや画素の一致は観測していません。

# Historical PRINTNORMAL240 launch conditions

[Case records](index.json) · [Later replay with pinned inputs](../printnormal240-fixed-native/README.md)

The frozen launch receipts pin identical ERB and configuration hashes for two Native runs and the public PyEmuera 3.0.0 run. Both Native runs contain eight distinct waits with markers before and after Return. The CLI received eight empty lines. All three exported histories are byte-identical. The six case records preserve the selected line, state, HTML string and raw log hashes. The original desktop event records remain in the frozen source. Natural Native exit, timing equivalence and pixel equality were unobserved.

