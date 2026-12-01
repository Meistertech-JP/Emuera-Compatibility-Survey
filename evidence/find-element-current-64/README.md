# 文字列配列検索の64条件

各ケースの固定ERB・設定、本家2回の保存ログ、公開3.0.0の保存ストリームと現行3.1.0.dev1の再実行ストリームを参照できます。4件のGATE条件は同じfixtureを共有します。64条件が61入力に対応します。現行版は本家の各マーカーに一致し、停止を伴う32条件の停止行を照合しました。本家の自然終了と異常停止後のVM状態は観測範囲外です。

# 64 string-array search conditions

Each case links the fixed ERB and settings, two archived Native logs, archived public 3.0.0 streams, and the current 3.1.0.dev1 replay streams. Four GATE conditions share a fixture, so 64 conditions map to 61 fixtures. Current CLI markers match Native. The verifier checks the reported stop line for the 32 stopping conditions. Native natural exit and post-error VM state were outside the observation scope.

保存結果を確認するコマンド / Verify stored evidence

    python -I -B evidence/find-element-current-64/check_stored.py SURVEY_ZIP

同じ固定入力をWindows Python 3.12.10で再実行 / Replay the fixed inputs on Windows with Python 3.12.10

    python -I -B evidence/find-element-current-64/check_stored.py SURVEY_ZIP --public PUBLIC_PYZ --candidate CANDIDATE_PYZ

1ケースを選ぶには末尾に --case CASE_ID を追加します。 / Append --case CASE_ID to select one condition.

