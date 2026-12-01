# PRINTKD212 and CASE289 current replay / PRINTKD212とCASE289の現行再実行

For PRINTKD212, the current candidate's entire saved text history is byte-identical to both archived Native histories. The replay of public PyEmuera 3.0.0 reproduces the archived standard streams, history and exit. The collection checks 88 individual marker blocks and the FORCEKANA interaction derived from four recorded conditions. The historical verdicts and the limits on GUI colors, fonts and Native process exit remain visible.

PRINTKD212では、現行候補の表示履歴全体が本家2回の保存ログと原バイト一致しました。公開3.0.0の再実行では保存stdout・stderr・表示履歴・終了値を再現しました。88件のマーカーブロックと、4条件から得られるFORCEKANAの集約ケースを確認しました。歴史判定と、GUIの色・フォントや本家の終了値に関する制限を維持しています。

For CASE289, the retained PyEmuera VM probe and the archived Native debugger observations agree on the selected variables after each of the three stops. The current candidate diagnostic matches the Native body and stop line. The historical raw-text serialization attempt and the later debugger readings are separate records.

CASE289では3つの停止条件について、PyEmueraのVM観測器と本家の保存デバッガー観測で、選択した停止後の変数値が一致しました。現行候補の停止行と診断本文も一致しました。歴史的なテキスト取得試行と後続のデバッガー観測は別の記録です。

## Windows replay / Windowsで再実行

    python -I -B evidence/printkd212-current-history/replay.py SURVEY_ZIP PYEMUERA_3_0_PYZ CANDIDATE_PYZ NEW_PRINT_OUTPUT
    python -I -B evidence/printkd212-current-history/verify_scoped.py SURVEY_ZIP NEW_PRINT_OUTPUT
    python -I -B evidence/case289-current-pyz/replay.py SURVEY_ZIP PYEMUERA_3_0_PYZ CANDIDATE_PYZ NEW_VM_OUTPUT

Use the engine SHA-256 values given in the replay script and verify the survey ZIP against the distribution manifest before execution.

エンジンは再実行スクリプトが指定するSHA-256のものを使い、調査ZIPは配布一覧のSHA-256と照合してから実行します。
