# 非前面の入力状態と描画領域の実Tk比較

[English](README.md)

本家の元のERBと設定を使い、候補 `657d600e` をWindowsとAlpine Linuxで参照GUIの通常起動クラス `GameClient` から実行しました。両OSでウィンドウを表示し、実測の描画領域は760×461ピクセルで、前面状態は偽でした。キーやマウス入力を送らず取得した5件の保存ログは、両OSとも本家と原バイトで一致しました。[入力](fixtures.zip)・[実行記録](readbacks.zip)・[対応とSHA-256](summary.json)

- `UIQUERY237` の3件では、非前面時の `GETKEY`、`GETKEYTRIGGERED`、`ISACTIVE` の戻り値、引数評価回数、メソッド実行後の `RESULT` を比較しました。
- `HOST247` の2件では、`CLIENTWIDTH` と `CLIENTHEIGHT` が実際の描画領域760×461を返すことを確認しました。`explicit_conhost` は元の調査で使われたケースIDです。今回の比較条件は実Tkです。

本家の原票は保存ログ採取までです。再生リストの端末条件には従来の判定を残し、実GUIで取得した結果を追補として登録しています。[端末と実GUIの再生記録](../native-v24/playlist-replays-review05/README.ja.md)

```console
python -B probe.py /path/to/product-source /path/to/PyEmuera.pyz fixtures.zip result
```
