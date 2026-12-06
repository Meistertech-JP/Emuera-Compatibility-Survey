# DISPLAYLINESの幅と折り返し

[English](README.md)

保存済み本家の `ERB/SEARCHBOUND01.ERB` と `emuera.config` をバイト単位で復元し、PyEmuera 3.2.0の参照Tk GUIで実行しました。本家の設定幅760pxとTEXTRENDERERの余白3pxから、比較幅を757pxに揃えています。5件の `OUTPUTLOG` 内の行を、開始マーカーから終了マーカーまで比較しました。両OSで `LINECOUNT` と状態行が一致し、Windowsでは同区間の表示行も5件とも一致しました。

LinuxのTkは指定されたＭＳ ゴシックに対して Noto Sans CJK HK を選択しました。例えば区切り文字の `-` はWindowsで9px、Linuxで6pxです。両OSとも、繰り返し文字列の末尾と折り返し位置で、最後に収まる文字までの幅が757px以下、次の文字を加えると757pxを超えることを実測しました。比較した5件のLinuxの行差は、今回のフォント計測で説明できます。端末版にある文字セル幅の差は、主再生の未確認として残ります。

| ケース | 本家／Windowsの区切り部分の行長 | Linuxの区切り部分の行長 |
|---|---:|---:|
| C202_13 | 84 | 126 |
| C202_14 | 84・2 | 124・4 |
| C202_15 | 84・2 | 83・3 |
| C202_17 | 84・2 | 83・3 |
| C202_18 | 84 | 72 |

C202_14、C202_15、C202_17の数には、先行する `P>` を含めます。本家の実測には保存履歴を使用し、今回の調査のために本家Windowsのフォント設定を変更していません。

[本家起動原票と入力](../shared-original-launches/index.json) · [Windows結果](windows.json) · [Linux結果](linux.json) · [両OSの原ログと計測応答](readbacks.zip)

再生する場合、上記の本家起動原票にある `multi-group-second-72-20261117/0` の `native-01` から、確認済みの3ファイルをZIPに用意します。格納名は `ERB/SEARCHBOUND01.ERB`、`emuera.config`、`native.bin`（保存履歴）です。第1引数に `tools/reference_gui` を収録する製品ソース展開先、第2引数に製品のpyzを指定します。LinuxではTkが使えるディスプレイを設定します。

```console
python -B probe_displaylines_tk.py /path/to/source /path/to/PyEmuera.pyz fixture.zip result
```
