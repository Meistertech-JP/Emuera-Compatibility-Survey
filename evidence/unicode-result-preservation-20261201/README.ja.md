# Unicode部分文字列の取得と結果変数

[English](README.md)

`UNICODE_UNIT_REGEX_OBSERVER_INVALID_STRLENU_20261116` の追加観測です。元試行では長さを調べる式で停止しました。今回は各部分文字列式の直前に、RESULTとRESULTS:0に個別の値を入れ、抽出直後に読みました。STRLENFORMUで長さを計測し、RESULTを書き換える前の観測です。

本家Emuera1824+v24、PyEmuera 3.0.0、固定した3.1.0.dev1候補のすべてで、771〜774とSENTINEL1〜SENTINEL4を保持しました。長さ1、該当するUTF-16の上位または下位サロゲートの検出、完了マーカーも一致しました。本家の自然終了は観測範囲外です。

[比較結果とSHA](readback.json)・[fixture](native/ERB/MAIN.ERB)・[本家出力](native/emuera.log)・[3.0.0の出力](public/stdout.bin)・[3.1.0.dev1の出力](candidate/stdout.bin)

Windowsでリポジトリの直下から次を実行できます。既存の隔離ハーネスを使用し、キーは送りません。PyEmueraの比較にはASCIIのマーカーを使うため、コンソールのコードページに依存しません。

```text
python -B evidence/unicode-result-preservation-20261201/replay.py . <lock-dir> <new-output-dir> <native-exe> <public-pyz> <candidate-pyz>
```
