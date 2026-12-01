# 回復計画260ケース / 260 recovery-plan cases

[ケース別台帳 / Case index](index.json)

元の2,898ケースの判定を維持しながら、回復計画の対象260件と、根拠となる公開ファイルを対応付けています。215件は両エンジンの保存出力、2件は元fixtureを使った待機解除の後続観測、43件は観測手順を修正した後続ケースです。別ケースで式の評価まで到達した5件は、元ケースで式が評価されたことを意味しません。ケース画面に、保存した比較結果と参照先を掲載しています。

オフライン検証は、判定、保存ファイルのハッシュ、43件の後続観測の選択行と関数呼び出し順を確認します。215件の比較欄は既存の照合票に基づきます。実機での全件再実行は含みません。

The index links the 260 recovery-plan cases to archived evidence and preserves the verdicts in the 2,898-case registry. It covers 215 cases with saved output from both engines, two wait-resumption cases observed later with the original fixtures, and 43 successor cases using corrected observation procedures. For five cases, the expression was reached in a separate case. The case pages show the recorded comparisons and link to their evidence.

Offline verification checks the verdicts, archived file hashes, and the selected lines and call order in the 43 successor observations. The comparison fields for the 215 cases come from the existing comparison records. Full live reproduction is outside the scope of this check.

```sh
python -I -B evidence/recovery-260/check_stored.py
```
