# 初期ケース10件と停止境界の追加比較

初期ケース10件は固定設定と記録用のERBで本家と両CLI版を新たに比較しました。元のERBと観測用のERBを両方収録しています。CASE289は本家の保存デバッガ出力4件と両PyEmuera版の停止行・状態を比較しました。OPCONT262は後続の観測器エラーまでに完了した2条件を、回収した原ログと新しいCLI出力で照合しました。

# Ten early cases and additional stop-boundary observations

Ten early cases have new Native and CLI logs under fixed settings. The original and instrumented ERBs are available together. CASE289 compares four archived Native debugger readings to the stop location and state of both PyEmuera builds. OPCONT262 reconciles three recovered logs with new CLI observations for two conditions completed before a later observer error.

```text
python -I -B evidence/pilot-and-stop-observations/check_stored.py SURVEY_ZIP
```
