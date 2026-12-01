# PRINTVKW・PRINTVDWでの待機解除と後続エラー

[ケース別比較と証拠参照](index.json)

原fixtureの本家表示履歴とPyEmueraのstdout・stderrを照合しました。空Enter後、双方が同じ順序でマーカーを出し、最初の引数で副作用を起こした後、7行目の第2引数でゼロ除算を検出しました。本家の表示履歴では空文字出力に対応する行に半角スペースが1文字あり、PyEmueraのstdoutでは空行でした。

後続の待機前後を比較する実行はOUTPUTLOGを2つ追加した別fixtureです。その実行のゼロ除算の位置は9行目です。比較した各出力の用途と原票のハッシュはケース別索引に記載しています。元の判定を維持しました。本家の自然終了とエラー後の変数値は未観測です。表示履歴とstdoutからエンジン内部の文字列値を判定することもできません。

# Wait resumption and subsequent error in PRINTVKW and PRINTVDW

[Case records and evidence references](index.json)

The original fixture captures contain Native display history and PyEmuera stdout and stderr. After empty Enter, both engines emitted the same markers in order, including the first argument's side effect, and detected division by zero in the second argument at line 7. The Native display history contains one ASCII space on the corresponding line. The CLI stdout line is empty.

The separate follow-up fixture adds two OUTPUTLOG checkpoints to observe the wait and its resumption. Its fault is on line 9. The case index records the scope and hashes for each capture. The historical verdict is preserved. Natural Native process exit and variable contents after the fault are unobserved. The external captures do not establish the engines' internal string values.

Run the archived-evidence check with `python -I evidence/wait-c15-direct-readback/verify.py SURVEY.zip result.json`.

## 原fixtureのCLI再実行 / CLI replay of the original fixtures

調査ZIPの展開先で、次のコマンドを実行します。WindowsのPython 3.12.10で、元の入力を公開3.0.0または固定候補f034で実行します。空Enter後はマーカーの順序と7行目のゼロ除算を確認し、EOFでは4行目の入力終了を確認します。f034の待機行は本家の保存表示履歴と同じ半角スペース1文字です。結果ZIPには生の標準出力と標準エラー出力も入ります。

Run the following command from the extracted survey. It replays the original inputs on Windows with Python 3.12.10 and either public 3.0.0 or the pinned f034 candidate. Empty Enter checks marker order and division by zero on line 7. EOF checks the input boundary on line 4. The f034 wait line contains the same single ASCII space as the saved Native display history. The result ZIP includes raw stdout and stderr.

```text
python -I -B evidence/wait-c15-direct-readback/replay_cli.py PYEMUERA.pyz NEW-RECEIPT.zip
```

[f034の実測原票 / f034 capture](f034-receipt.zip) · SHA-256 `1fdafeea97c4bcd8ead9de4ac7541d74ffcbf1ad7a4ad93ae288417d8808d3c7`

