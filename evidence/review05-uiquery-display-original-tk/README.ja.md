# 背景操作と描画行の実Tk比較

[English](README.md)

本家の保存入力と同じERB名・バイト列・設定を使い、候補 `657d600e` をWindowsとAlpine Linuxの実Tkで実行しました。各ウィンドウをマップし、入力操作を送らずに、保存されたログとJSONLの実行記録を採取しました。[入力](fixtures.zip)・[ログとJSONL](readbacks.zip)・[ケース・原票・SHA-256](summary.json)

- `UIQUERY236` の8件はWindows・Linuxとも、Nativeの `OUTPUTLOG` とBOM・改行を含めて原バイト一致しました。比較の範囲は保存された出力です。本家の自然終了は記録されていません。端末での再生結果には元の判定を保持しています。
- `DISPLAYLINES202` の13・14・15・17・18は、両OSで状態行が一致しました。Windowsは表示行も5件すべて一致しました。Linuxでは15・17の表示行を順につなぐと同じ文字列になりました。13・14・18は区切り線の生成文字数にも差があります。各ケースで状態行、折り返しを含む物理行、連結後の文字列の判定を記録しています。

描画幅757ピクセルで、`-` の計測幅はWindowsが9ピクセル、Linuxが6ピクセルでした。`DRAWLINE` の84文字と126文字は、いずれも756ピクセルです。パターン `ab` の区切り線も、Windowsの84文字とLinuxの72文字がそれぞれ756ピクセルでした。計測要求・応答と保存行の双方を原票で確認できます。

同梱の入力ZIPを、既存の参照GUI検証器に指定します。製品ソースとpyzはSHA-256を台帳と照合して使用してください。[検証器](../review05-graphics-original-tk/probe_graphics_original_tk.py)

```console
python -B probe_graphics_original_tk.py /path/to/product-source /path/to/PyEmuera.pyz fixtures.zip result
```
