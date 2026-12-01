# Fixed Native inputs and current CLI / 本家の固定入力と現行CLI

For these 23 cases in 11 launches, Native Emuera input bytes are identified by the archived Native receipts and agree with the inputs retained in the later comparison. The historical public CLI invocation records preserve output and exit evidence, with no input hashes. When replayed with the pinned Native inputs, release 3.0.0 reproduced those public CLI streams. The current development candidate matched the selected Native markers in all 23 cases. Its raw streams and exit values also matched the archived fixed-input follow-up across all 11 launches. The 15 matching and 8 differing historical verdicts are retained.

23ケース、11起動の本家Emuera側の原入力を保存済みの本家起動票と後続比較の両方から照合しています。公開3.0.0の旧起動票には出力と終了値が残り、入力ハッシュは記録されていません。本家側で固定した入力による公開3.0.0の再実行で、その保存出力を再現しました。現行開発候補は23件すべてで本家の比較マーカーと一致し、11起動すべてで後続比較時の出力・終了値と一致しました。元の判定は一致15件、差異8件のままです。

## Windows CLI replay / WindowsでCLIを再実行

    python -I -B evidence/invocation-current-cli-23/replay_from_public_zip.py SURVEY_ZIP CANDIDATE_PYZ NEW_OUTPUT_DIRECTORY

The candidate is identified by SHA-256 in index.json. Verify the archive hash against its distribution manifest first. The recipe uses subprocess streams and retained Native evidence.

開発候補のSHA-256はindex.jsonで確認できます。先に配布一覧と調査ZIPのハッシュを照合してください。CLIは子プロセスで実行し、本家の結果は保存済み証拠を用います。
