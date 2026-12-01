# 優先saveケースのバイリンガル証拠ビュー

[English](README.en.md) · [オフラインHTML](index.html) · [統合手順](INTEGRATION.md)

この独立パッケージは、survey case mapのSAVEVAR 11件と `corrupt_save` 3件を、入力、Emuera Native、PyEmuera 3.0.0、比較結果の4面で表示します。HTMLはオフラインで動作し、条件・case IDで検索できます。添付ファイルはケースごとの相対リンクです。

入力fixture、save、Nativeログ、PyEmuera 3.0.0のstdout/stderrは原バイトを収録し、SHA-256とサイズを検証します。HTMLのログプレビューは表示用に改行コードをLFへ正規化しますが、添付ファイルは原バイトのままです。SAVEVAR Analysisの3ログには私有絶対パスが含まれるため、元ログのSHA-256を記録した正規化要約だけを収録します。その3件は元出力バイトと同一ではありません。

SAVEVAR parser 10件は、Nativeが引数別診断を記録する一方、PyEmuera 3.0.0が `E_SOURCE_UNIMPLEMENTED` で先に停止する比較です。3.0.0が各引数をどうparseするか、SAVEVARによる永続化、後続処理は確認できません。11件目はAnalysisモードの静的診断です。ゲーム実行の比較ではありません。LOADGLOBALの破損データはNative `global.sav` とPyEmuera `global.json` の各形式を個別に変異させています。同じ破損バイト列の比較ではありません。LOADCHARAは5条件を含み、破損型のNative自然終了は未観測でrunnerによるcleanup終了です。

再生成と検証はリポジトリルートで実行します。

```powershell
python -B evidence/priority-savevar-corrupt-readback-20261124/build.py
python -I -B evidence/priority-savevar-corrupt-readback-20261124/validate.py
python -I -B evidence/priority-savevar-corrupt-readback-20261124/test_caseviews.py
```

検証はケースIDとcase-map pointer、全添付のバイト数・SHA-256、SAVEVAR入力とログの対応、破損saveのサイズ・値・単一byte変化、生成HTMLとmanifest、私有パス不在を確認します。engineを再実行しません。

権利表示は[Emuera原ライセンス](licenses/Emuera1824-v24-license-original.txt)、[PyEmueraライセンス](licenses/PyEmuera-3.0.0-LICENSE.txt)、[第三者表示](licenses/PyEmuera-3.0.0-THIRD-PARTY-NOTICES.md)を参照してください。素材はユーザー指定の権利承認済みローカル記録から選んでいます。エンジンの表示だけで各fixtureや派生ログの権利範囲を追加確定するものではありません。
