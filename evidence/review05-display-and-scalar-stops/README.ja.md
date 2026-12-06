# review-05の表示・UTF-16診断

[English](README.md)

元のERB・設定と保存済みの本家ログを使い、WindowsとLinuxの実Tkで調べました。使用した実行物と観測点は[観測索引](summary.json)で確認できます。

- 背景やボタンマップを操作するCBG系18件は、両OSで保存表示が本家ログと原バイトで一致しました。保存したログに含まれる状態値と処理順を比較しています。
- `PRINT_PALAM` の2件は、Windowsで表示行が本家ログと原バイトで一致しました。Linuxの25個の空白は100 px、Windowsでは225 pxでした。Linuxで先頭の空白が減る位置は、各項目と列の実測幅から再現できました。比較票には空白や折り返しを含む元の表示行と計測幅を保存しています。
- `ENCODETOUNI` の式・命令形式は、低サロゲート位置での停止見出し、診断本文、パラメーター名が両OSで本家と一致しました。分割した高サロゲートの追加条件も実測で確認しました。製品の診断コードは `E_ARGUMENT` です。

端末の主再生に追加した9件には、入力待ち前に関数結果が確定する5件、`PRINT_PALAM` の論理表示行2件、UTF-16停止診断2件が含まれます。GUIを使うCBGの調査結果は実Tk条件に登録しています。

[実Tkの原票](tk-readbacks.zip) · [再生用fixture](fixtures.zip) · [端末の両OS比較票](../native-v24/playlist-replays-review05/main-displays-and-scalars-7c93d0a3.zip)

## 再確認

製品ソースZIPを展開し、Tkが使える環境で実行します。

```console
python -B ../review05-graphics-original-tk/probe_graphics_original_tk.py /path/to/product-source /path/to/PyEmuera.pyz fixtures.zip result
```

原票の `wire.jsonl` には `font.measure` と `host.reply` があり、各項目の描画幅と列幅を読み取れます。CLRのスタックフレームと本家の終了コードはこの比較の対象外です。
