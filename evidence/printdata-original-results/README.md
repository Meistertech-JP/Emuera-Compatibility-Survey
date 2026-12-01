# PRINTDATA family follow-up / PRINTDATA系の追加照合

The comparisons link the original fixture and three archived run records to a replay of the published 3.0.0 and the 3.1.0 development candidate. The 3.0.0 stdout, stderr and exit code agree with its archived records in all 61 cases. The candidate agrees with the saved Native observations at the selected completion markers and ten state fields in 37 cases, and at the selected stop markers, line and diagnostic text in 24 cases. Seven waits use an explicit CRLF input in the replay. Native observations come from the two archived launches. The historical verdicts and the limits on observing uncalled bodies are retained.

元のfixtureと3本の保存起動票を、公開3.0.0と3.1.0開発候補による再実行に結び付けています。公開3.0.0のstdout・stderr・終了コードは61件すべてで保存記録と一致しました。開発候補は、37件で本家原票の到達・完了マーカーと状態10項目、24件で停止マーカー・行番号・診断本文が一致しました。待機がある7件の再実行にはCRLFを明示的に入力しています。本家の観測は保存済みの2走です。歴史判定と、未呼び出しの本体を観測していないという制限を維持しています。

To verify the linked assets / 参照した証拠ファイルの検査

    python evidence/printdata-original-results/check.py <survey.zip>
