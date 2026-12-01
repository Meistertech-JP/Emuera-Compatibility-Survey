# 保存起動票と出力 / Original launch records and output

各ケースの索引は、当時の起動票から抽出した実行体・入力のSHA-256と、同梱する入力・出力を結び付けます。起動票そのもののSHA-256も記録しています。共有実行のログには他ケースの観測も含まれます。終了コードを観測できた場合は対応する票に記載しています。

The index links the bundled inputs and outputs to the engine and input hashes recorded at the time. It also records the SHA-256 of each source receipt. Shared logs contain observations from other cases in the same run. An exit code is recorded where it was observed.

検証 / Verification

```text
python check.py <survey.zip>
```
