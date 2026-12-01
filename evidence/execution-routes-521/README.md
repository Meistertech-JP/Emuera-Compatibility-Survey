# 調査証拠・実行入口521件 / Evidence and execution routes for 521 cases

[ケース別索引 / Case index](index.json)

従来の索引で元入力の直接参照が不足していた374件と、出力の直接参照が不足していた153件を照合しました。重複は6件です。索引は各ケースについて、保存観測、後続実行、元の観測が到達しなかった境界を識別し、該当する記録を示します。元の判定は当時の観測に対応します。新しい実行で同じ出力を得た場合でも、当時の入力ファイルの来歴が未確認なら、その制約は継承します。

Windowsで再実行する場合は、以下の手順に従い、各記録に記載したSHA-256のエンジンを使います。調査ZIPは展開し、展開先のルートから実行してください。WindowsのGUI実行や実時計の条件付き観測は、ケースごとの説明を参照してください。

This index addresses 374 cases with incomplete direct input references and 153 with incomplete direct output references in the earlier inventory, with six cases in both groups. It links archived observations, later runs, and recorded boundaries that prevented the original observation. Historical verdicts retain the scope of the original runs. A later run reproducing an output does not establish the provenance of an undocumented historical input.

For Windows replay, extract the survey ZIP and run from its root using the engine files identified by SHA-256. For GUI runs and live-clock observations, follow the case-specific instructions.

| ケース / Cases | 確認できる範囲 / Verification scope |
|---|---|
| 103 | 両CLI版の標準出力・標準エラー・終了コードと指定の保存状態。本家側は保存観測。 Both CLI stream sets, exit status and specified file state. Native observations are archived. |
| [4](../chara-array-invocation-161/invocation-readback.json) | キャラクター配列の元入力と最終候補。 Original character-array inputs and final candidate. |
| [3](../legacy226-restored/arraymutation180-public-invocation.json) | 配列変更の元起動票と再実行結果。 Original array-mutation invocation and replay. |
| [93](../shared-cli-current-93/README.md) | 14共有起動で、両CLI版のストリームと終了コード。 Both CLI stream sets and exit status across 14 shared launches. |
| [23](../invocation-paired-23/README.md) | 本家と両CLI版の再実行。元CLI入力は起動票と同じ保存フォルダーから回収済み。 Replay of Native and both CLI versions. Historical inputs were recovered from the directories containing their launch records. |
| [4](../active-key-foreground/README.md) | Windows前面・キー解放の比較。 Foreground key-release comparison on Windows. |
| [149](../historical-shared-149/README.md) | 保存した履歴・診断の再照合。 Saved history and diagnostic verification. |
| [2](../printwait-resumption-followup/ORIGINAL_FIXTURE_REPLAY.md) | 元のERBで空Enter後の継続と停止を確認。 Original ERBs with measured post-Enter resumption and stopping point. |
| [4](../active-key-foreground/NATIVE_KEY65_SAMPLING.md) | 同じ本家2走におけるキー65の非押下採取。 Key-65 release samples across the same two Native runs. |

```text
python -I -B evidence/execution-routes-521/check_stored.py SURVEY_ZIP
python -I -B evidence/scoped-cli-current-103/replay_from_survey.py SURVEY_ZIP PUBLIC_PYZ CANDIDATE_PYZ NEW_REPORT_JSON --survey-sha256 SURVEY_ZIP_SHA256
```

103件のうち1件だけ再実行する場合は `--case THROW01` のように指定します。複数指定できます。以前の103件の原票を照合する場合は、[保存照合手順](../scoped-cli-current-103/README.md)を利用してください。

Use `--case THROW01` to select a single case among the 103, repeating the option to select more cases. For the earlier receipts, see the [archived verification guide](../scoped-cli-current-103/README.md).
