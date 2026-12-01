# 回収した設定での本家追試 / Native follow-up with recovered configurations

設定の事前SHAが旧起動票にない6件は、回収設定を固定し本家を隔離デスクトップで追試しました。5件は `QUIT` の直前に `OUTPUTLOG` を加えた観測用ERBで本家の出力を保存し、元のERBを使った公開3.0.0の出力と照合しました。PRINTW01は元のERBの画面クロップで、ABCとEnterの前後にそれぞれWAITMARKとAFTERWAITを確認しました。別走のログ取得用ERBは2回目の待機に入る直前にだけ `OUTPUTLOG` を加えています。旧起動時の設定SHA、本家の自然終了、GUIとCLIの出力全体の一致は確認範囲外です。[追試の入力・生ログ・画面](index.json)

The six cases without a historical prelaunch configuration hash were repeated in Native Emuera on a private desktop with the recovered configuration pinned. For five cases, an observation fixture inserted `OUTPUTLOG` immediately before `QUIT`; the selected rows were checked against public 3.0.0 output from the original fixture. For PRINTW01, display crops from the original fixture show WAITMARK before ABC and Enter, and AFTERWAIT afterward. A separate observation run inserted `OUTPUTLOG` immediately before the second wait. The historical prelaunch configuration hashes, natural Native exit, and full GUI-to-CLI output equality are outside the observation scope. [Follow-up inputs, raw logs and display captures](index.json)

Run the saved-observation checks from the repository root:

```text
python -I -B harness/verify_historical_observations.py --case E143F --case TERNARY01 --case ORDER01 --case DECL10 --case GLOBAL03 --case PRINTW01
```
