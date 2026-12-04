# 実時計の形式と値の区間照合

CLOCKLIVE199の7ケースとP37を対象としました。保存されている本家Emuera 1.824+v24のログ3件と、固定したPyEmueraのWindows・Alpine Linux、CPython・PyPyから取得した8件を照合しました。

各実行の取得値を、同じ実行の起動前後のローカル時刻に照らして検査します。整数の秒・ミリ秒は西暦1年1月1日を起点とし、暦日時数値と文字列は実際の形式で復号します。区間の端点は各値の分解能に切り捨てます。秒とミリ秒の値や表示形式、命令形の格納先、P37の隣接している初期値をログから読み取れます。

| 入力 | 本家原票 | 候補原票 | 照合範囲 |
| --- | ---: | ---: | --- |
| [CLOCKLIVE199](CLOCKLIVE199/) | 2 | 4 | 7ケース。8欄の形式・値・区間と完了マーカー |
| [P37](P37/) | 1 | 4 | RESULTとRESULTSの形式・値・区間、隣接欄 |

P37は、元のGETTIMEの後にOUTPUTLOGを追加した[別の観測用ERB](../p37-clock-replay-evidence-197/inputs/P37.replay.ERB)です。[元の起動条件](../p37-clock-replay-evidence-197/historical-launch-readback.json)を残しています。各原票の日時は走行ごとに異なり、比較は同じ時計値を注入した試験や測定精度の試験を含みません。

## Live-clock values and formats

The seven CLOCKLIVE199 cases and P37 use three preserved Emuera 1.824+v24 logs and eight PyEmuera captures from Windows and Alpine Linux with CPython and PyPy.

The verifier decodes the calendar, integer epoch and formatted string fields and checks each value against the interval recorded for the same launch. The endpoints are truncated to the field's resolution. For P37, the verifier also checks the adjacent RESULT and RESULTS fields. The fixture with OUTPUTLOG is a separate replay condition. These observations cover formats, fields and run intervals.

The logs, local intervals and their provenance are in [CLOCKLIVE199](CLOCKLIVE199/) and [P37](P37/). Run `python -B evidence/review05-live-clock-intervals/verify_intervals.py` from the Survey root to verify all eleven receipts offline.
