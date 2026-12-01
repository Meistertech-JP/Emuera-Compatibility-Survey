# 後続ケースの比較と停止位置

比較画面のログは保存した本家Emuera1824+v24・公開PyEmuera 3.0.0の出力と、同一入力で得た開発候補3.1.0.dev1の出力です。CONVERTとUnicodeの元試行は中断のままです。比較に使える結果は別の後続ケースで得ています。SAVEVAR・LOADVARで観測できたのは停止までです。命令後に予定していた20項目は未到達です。

調査ZIPのルートで保存証拠を照合できます。

```console
python -B evidence/successor-boundary-followups/verify.py
```

開発候補を再実行する場合は、索引の `inputs` に従って一時バリアントフォルダーへ入力を配置し、空の `CSV/` を作ります。索引に記録されたSHAのpyzを使用し、同じフォルダーで `python PYZ --renderer stream --no-wait .` を空の標準入力で実行します。
