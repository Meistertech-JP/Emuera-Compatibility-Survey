# 描画調査とCLI実行 / Graphics observations and CLI replay

80件の本家保存履歴、公開3.0.0の停止診断、開発版CLIのstdout・stderr・終了値を参照できます。開発版CLIは本家側の保存入力を使用しました。スプライト2件では当時の公開版の入力にない画像・CSVを本家側と揃えています。確認したのはCLIから観測できる値と診断です。描画結果は本家の証拠を参照してください。

The records link saved Native histories, public 3.0.0 stop diagnostics, and the development CLI's stdout, stderr and exit status for 80 cases. The development CLI used the archived Native inputs. Two sprite cases use image and CSV files absent from the archived public input set. These CLI captures cover values and diagnostics. The Native evidence remains the source for visual results.

検証 / Verification

```text
python check.py <survey.zip>
```
