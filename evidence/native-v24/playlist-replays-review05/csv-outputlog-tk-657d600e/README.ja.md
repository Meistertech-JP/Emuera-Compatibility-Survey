# CSVケースのOUTPUTLOGと実GUIの折り返し

[English](README.md)

`CSV_REMAINING_00_GATE_OWN_NORMAL_OFF_20261116` の元のERB・CSV・設定を使い、候補 `657d600e` をWindowsとAlpine Linuxの実Tkで実行しました。ウィンドウ幅は設定上760ピクセルで、両環境の描画幅は実測757ピクセルでした。[入力](fixture.zip)・[本家ログの参照](native.json)・[両OSの生ログ](readbacks.zip)

| 実行環境 | 保存ログの行数 | 本家との原バイト比較 | 折り返しを連結した結果 |
| --- | ---: | --- | --- |
| 本家Windows | 183 | 比較基準 | 150行 |
| PyEmuera Windows 実Tk | 183 | 一致 | 150行すべて一致 |
| PyEmuera Alpine Linux 実Tk | 186 | 折り返し位置が異なる | 150行すべて一致 |

連結には各原票の `soft_wrap_spans` に記録した隣接行だけを使い、文字と順序を保持しました。行末の区切りで生じる空要素は行数の集計から除いています。

最初に差が出た行の折り返しを別の実Tkウィンドウで測定しました。Windowsでは指定したＭＳ ゴシックが選ばれ、84文字で756ピクセル、85文字で765ピクセルでした。LinuxではNoto Sans CJK HKが選ばれ、73文字で755ピクセル、74文字で766ピクセルでした。描画幅757ピクセルを超える境界が、両OSで保存された折り返し位置と一致しました。[Windowsの観測](windows.json)・[Linuxの観測](linux.json)

この比較はGUIで保存したログを扱います。主シナリオの端末再生と実GUIは別の条件で記録しています。

再実行するには、fixture ZIPを空の書き込み可能なフォルダーへ展開し、製品の参照GUIを起動してください。ERBは入力待ちなしで実行されます。保存ログは展開先の `.pyemuera/logs/emuera.log` に出力されます。

```console
python -m tools.reference_gui "/path/to/extracted-fixture" --engine "/path/to/PyEmuera.pyz"
```
