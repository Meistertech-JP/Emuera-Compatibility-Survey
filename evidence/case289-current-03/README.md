# CASE289 エラー停止後の状態

元のERB・ERH・設定を用い、インクリメントの非変数式、デクリメントの非変数式、および定数へのデクリメントを照合しました。本家の保存デバッガー出力、公開3.0.0、3.1.0.dev1で、停止行と選択した変数の停止後の値が一致しました。開発版では診断本文も本家と一致します。観測範囲は指定した変数と停止条件です。元の試行判定は維持しています。

ZIPから `check_stored.py` を取り出し、`python check_stored.py survey.zip` を実行すると、保存記録の照合ができます。再実行する場合は、固定版pyzを `--public PUBLIC.pyz --candidate CANDIDATE.pyz` で渡してください。比較は単独pyzからVMを読み込み、例外発生後に変数を観測します。

# CASE289 state after a fatal error

Using the original ERB, ERH and settings, the comparison covers increment and decrement on non-variable expressions, and decrement on a read-only variable. The archived Native debugger output, PyEmuera 3.0.0 and 3.1.0.dev1 agree on the stop line and selected post-error values. The development build also matches the Native diagnostic body. The scope is limited to the selected variables and stop condition. The historical verdicts are preserved.

Extract `check_stored.py` and run `python check_stored.py survey.zip` to check the archived records. To replay, pass the pinned executables as `--public PUBLIC.pyz --candidate CANDIDATE.pyz`. The verifier loads the VM directly from each standalone pyz and observes its selected variables after the exception.

