# 本家と現行版の追加照合 / Current build and Native comparisons

[ケース別索引 / Case index](index.json)

| 対象 / Cases | 収録した結果 / Recorded result |
|---|---|
| 待機 / Wait (6) | 元の本家2走と公開CLIのERB・設定が同一であることを凍結レシートから確認。現行CLIの出力履歴は本家と原バイト一致。 Original Native and public CLI receipts agree on the ERB and configuration. The current CLI history matches the archived Native history byte for byte. |
| 既存スプライトの色取得 / Existing sprite color (2) | BMP・定義CSVを含む4入力をそろえて3者を実行。現行CLIと本家のログが一致。 Three engines were run with the same four inputs, including the bitmap and sprite CSV. The current CLI and Native logs match. |
| 元CLI入力ハッシュ未記録 / Historical CLI input hash unavailable (23) | 固定入力11組で3者を再実行。現行CLIは23件で本家の観測マーカーと一致。 All three engines were rerun on 11 fixed inputs. The current CLI matches the Native markers for 23 cases. |

待機6件の公開派生記録には、元レシートのアーカイブ内位置、ハッシュ、照合した入力ハッシュを収録しています。保存結果は解除後の観測を対象とし、キー入力の時間差、ピクセル、本家の自然終了は測定していません。旧CLI入力ハッシュが残っていない23件は、保存された本家側の固定入力を使用して再実行しました。

For the six wait cases, the derived record lists the internal archive member names, receipt hashes, and verified input hashes. Observations cover continuation after release. Input timing, pixel equivalence, and natural Native exit were outside the measurement. For the 23 cases without historical CLI input hashes, the new runs use the archived Native inputs.

```text
python -I -B evidence/current-three-engine/check_stored.py SURVEY_ZIP
python -I -B evidence/invocation-paired-23/replay.py SURVEY_ZIP NATIVE_EXE PUBLIC_PYZ CANDIDATE_PYZ SHARED_LOCK_DIRECTORY NEW_OUTPUT_DIRECTORY --survey-sha256 SURVEY_ZIP_SHA256 --candidate-sha256 3db83247711c749795022a324c2d2237a882604450758be67b4cffd7f7c1b10b
```

後者のWindows実機手順と必要条件は[23件の再実行手順](../invocation-paired-23/README.md)を参照してください。 See the [Windows rerun guide](../invocation-paired-23/README.md) for the second command's prerequisites.
