# 配列探索・制御構文・照会の再比較

Windowsで公開版PyEmuera 3.0.0と開発版3.1.0.dev1の固定バイナリを実行し、保存済みEmuera1824+v24の観測と73ケースを照合しました。HTMLとindex.jsonには、本家・公開版・開発版の観測と原票へのリンクを収録しています。MATCH・CMATCHで本家ログの行末が表示幅で切れている場合は、保存されている部分を比較しています。旧版で生じた差と既存の調査判定はそのままです。ウィンドウ・キー操作のCLASSIC243は可視の従来型Windowsコンソールを必要とするため、今回の73件には含みません。

# Array search, control flow and lookup replays

The pinned PyEmuera 3.0.0 and 3.1.0.dev1 builds were run on Windows and compared against saved Emuera1824+v24 observations for 73 cases. The browser and index.json show observations for all three engines with links to the underlying records. Where a native MATCH or CMATCH log line ends at the display boundary, the comparison uses the visible portion. Historical verdicts are preserved. The CLASSIC243 window and keyboard cases require a visible classic Windows console and are outside this replay result.

From the extracted survey directory, verify the packaged evidence, then replay the fixtures using the PyEmuera builds pinned in index.json. Use a new output directory.

    python -I evidence/matcharray-control-and-lookup-current/check.py SURVEY.zip
    python -I evidence/matcharray-control-and-lookup-current/replay.py SURVEY.zip RELEASE.pyz CANDIDATE.pyz RUNS
    python -I evidence/matcharray-control-and-lookup-current/verify_scoped.py SURVEY.zip RUNS

The shared replay script also probes the CLASSIC243 host precondition. Its classifier expects the non-interactive host used for this comparison.
