# 保存観測とCLI再実行

この索引は、保存した本家Emuera1824+v24の観測に対する、公開版3.0.0・開発版c038bb81での比較と再実行手順を155ケースに結び付けます。各ケースの条件と判定は原票を参照してください。すでに別経路が記録されているFIND系の1件も、FIND用スクリプトでは再実行します。共有fixtureでは、各ケースに属する出力範囲を索引で示します。

表示行に残る5件の差は、埋め線の幅と折り返しです。待機は、保存本家のキー入力後の出力をCLIのパイプ入力と比較します。入力時刻と画面のピクセルは比較範囲外です。エラー事例では診断と停止行を照合し、事後状態は観測していません。

# Archived observations and CLI replays

This index links 155 cases to replays with PyEmuera 3.0.0 and development build c038bb81, and to saved Emuera1824+v24 observations. The FIND program also runs one fixture case that already had a replay procedure. A shared fixture can exercise several cases. Refer to each indexed condition for its output scope.

Five display-line cases retain width or line-wrapping differences. Wait cases compare logged Native output following key input with CLI pipe input. Event timing and rendered pixels are outside that comparison. Error cases establish diagnostics and the stop location within their recorded scope.

Run on Windows from the extracted survey. Use separate, new output paths for the commands that create a run directory.

    python -I evidence/alternate-evidence-replays-current/check.py SURVEY.zip
    python -I evidence/alternate-evidence-replays-current/replay_find_element.py SURVEY.zip --public RELEASE.pyz --candidate CANDIDATE.pyz
    python -I evidence/alternate-evidence-replays-current/replay_array_range.py SURVEY.zip RELEASE.pyz CANDIDATE.pyz ARRAY_RUNS
    python -I evidence/alternate-evidence-replays-current/replay_shared.py SURVEY.zip RELEASE.pyz CANDIDATE.pyz DISPLAY_RUNS display
    python -I evidence/alternate-evidence-replays-current/verify_shared.py DISPLAY_RUNS display
    python -I evidence/alternate-evidence-replays-current/replay_shared.py SURVEY.zip RELEASE.pyz CANDIDATE.pyz CSV_RUNS csv
    python -I evidence/alternate-evidence-replays-current/verify_shared.py CSV_RUNS csv
    python -I evidence/case289-current-pyz/replay.py SURVEY.zip RELEASE.pyz CANDIDATE.pyz CASE289_RUNS
