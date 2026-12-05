# 補助試験の本家基準再生

PyEmuera 3.2.0の行連結・`_Rename.csv` 修正後の候補を、Emuera 1.824+v24の保存ログと照合しました。Windows 10のCPython 3.12.10と、Alpine LinuxのCPython 3.14.10で補助83モードを再生し、いずれも観測範囲で51モードが一致、32モードが未確認でした。

新たに確認できた27モードは、置換20モード、行連結の出力2モード、不正な行連結の拒否5モードです。出力の空白と順序を保持し、拒否理由からは本家が付けた例外型名だけを除いて比較します。拒否5モードの本家ログには行番号がないため、照合範囲は拒否理由です。起動時のホスト表示と本家プロセスの自然終了は、これら27モードの照合範囲外です。

[実行環境・エンジンと原票のSHA-256](replays.json)を固定しています。[Windowsのケース別原票](windows-cases.jsonl)と[Linuxのケース別原票](linux-cases.jsonl)は、各ケースの観測範囲、照合した値と出典、判定、未確認の理由を記録します。[直前候補の解析ログの照合](../supplemental-analysis-review05/README.ja.md)も参照できます。

```console
python -B tools/replay_survey.py supplemental --engine ../PyEmuera.pyz --output ../supplemental-replay
```
