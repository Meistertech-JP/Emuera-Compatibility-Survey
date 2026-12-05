# 補助83モードの本家比較

同一SHA-256のPyEmuera 3.2.0候補を、Windows 10のCPython 3.12.10とAlpine LinuxのCPython 3.14.10で再生しました。Emuera 1.824+v24の保存観測と照合した83モードは、両環境とも各ケースの観測範囲で一致しました。

通常の前処理、マクロとラベル、読み込み拒否の観測を追加しました。出力ログがあるケースでは行順序・空白を保持します。予期しない実行時エラーでは、停止の種類、位置、例外を照合範囲に含めます。CLRのスタックフレーム、本家プロセスの自然終了、ホストによるログファイル生成は、該当する比較の範囲外です。

[エンジン・実行条件・原票のSHA-256](replays.json)から、[Windowsのケース別結果](windows-cases.jsonl)と[Linuxのケース別結果](linux-cases.jsonl)を照合できます。[行連結修正時点の記録](../supplemental-logical-reader-review05/README.ja.md)も保存しています。

```console
python -B tools/replay_survey.py supplemental --engine ../PyEmuera.pyz --output ../supplemental-replay
```
