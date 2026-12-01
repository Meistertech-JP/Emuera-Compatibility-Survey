# 描画・演算子・正規表現の再実行

Emuera1824+v24の保存観測に対するWindows CLI比較を収録します。画像系80件は公開版と現候補の終了コード・両ストリームの再現を確認しています。現候補では終了0が60件、終了1が20件です。CLI比較から画面のピクセルや操作順の一致は判断できません。

観測式を補正した演算子43件は、旧ケースと後続の実測を追跡できます。旧ケースの未到達判定を維持しています。正規表現5件とSTRCMP4件は現候補で選択観測・停止位置を再照合しました。

# Graphics, operator and regex replays

This collection records Windows CLI checks against archived Emuera1824+v24 observations. Both PyEmuera builds reproduced their recorded exit codes and stream bytes for all 80 graphics cases. The candidate exited successfully for 60 and returned an error for 20. These observations cover CLI behavior.

For 43 operator cases the historical source case and the follow-up with a corrected observer are both identified. The correction leaves the historical verdict intact. Five regex-order and four STRCMP cases reproduced the recorded selected observations under the pinned candidate.

Use the scripts below from the extracted survey on Windows with the pinned PyEmuera 3.0.0 and 3.1.0.dev1 binaries. Replace SURVEY.zip, RELEASE.pyz, CANDIDATE.pyz and each new output directory accordingly.

    python -I evidence/graphics-operator-and-regex-replays-current/check.py SURVEY.zip
    python -I evidence/graphics-operator-and-regex-replays-current/replay_graphics.py SURVEY.zip RELEASE.pyz CANDIDATE.pyz evidence/graphics-operator-and-regex-replays-current/graphics-expected.json GRAPHICS_RUNS
    python -I evidence/graphics-operator-and-regex-replays-current/replay_opcont.py SURVEY.zip RELEASE.pyz CANDIDATE.pyz evidence/graphics-operator-and-regex-replays-current/opcont-expected.json OPERATOR_RUNS
    python -I evidence/graphics-operator-and-regex-replays-current/replay_isolated.py SURVEY.zip RELEASE.pyz CANDIDATE.pyz ISOLATED_RUNS
    python -I evidence/graphics-operator-and-regex-replays-current/replay_regex.py SURVEY.zip --public RELEASE.pyz --candidate CANDIDATE.pyz
