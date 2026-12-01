# 正規表現の評価順と文字列比較

STRCOUNTとREPLACEの5件は本家の保存ログを使い、現行候補で引数の評価順、異常時の停止行と診断を照合しました。STRCMPの4件は本家の保存画面を使い、比較結果を現行候補で確認しました。本家の自然終了や旧CLI側で使われた設定が原票に記録されていない場合は、確認範囲に含めていません。

# Regex evaluation order and string comparison

Five STRCOUNT and REPLACE cases compare archived Native logs against the development build, including argument evaluation order and error boundaries. Four STRCMP cases compare archived Native screenshots against the development build. Natural Native exit and the historical CLI configuration are outside the comparison wherever the original record lacks them.

保存証拠の検証 / Stored evidence verification

    python -I -B evidence/regex-strcmp-current-09/check_stored.py SURVEY_ZIP

Windows Python 3.12.10で現行9件と公開3.0.0のSTRCMP 4件を再実行 / Replay all nine development cases and four public STRCMP cases on Windows Python 3.12.10

    python -I -B evidence/regex-strcmp-current-09/check_stored.py SURVEY_ZIP --public PUBLIC_PYZ --candidate CANDIDATE_PYZ
