# 色設定15条件の元起動記録 / Original launches for 15 color conditions

[起動条件・採用結果 / Launch conditions and adopted observations](setcolor-original-launches.json)

凍結原票の本家起動メタデータで、実行体、ERB、設定、ログを照合しました。同梱の起動記録は、元の起動票から必要な項目を抜き出したものです。公開PyEmueraの元起動票には入力SHAの記録がないため、同じ実行フォルダーのファイルと当時の比較票を照合しました。同梱の検証器は、調査ZIPにある元ERB・設定・ログと採用結果の対応を確認します。本家の自然終了は観測していません。

The archived Native run metadata binds the executable, ERB, configuration and log. The included record is a projection of the original launch information. The original public PyEmuera launch records omit input hashes. The input files from the same run directories were cross-checked against the original comparison. The verifier checks the inputs, logs and adopted observations in the survey ZIP. Natural Native exit was unobserved.

```text
python -I -B -X utf8 evidence/priority-multi-condition-inputs-176/verify_public_conditions.py SURVEY_ZIP --setcolor-launches
```
