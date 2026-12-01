# 起動記録に入力ハッシュがない23ケースの固定入力による再観測

元の本家起動記録に結び付いたERBと設定を使い、本家・PyEmuera 3.0.0・PyEmuera 3.1.0.dev1をWindowsで実行しました。ケース別の観測は `index.json` に、11回分の固定入力と各エンジンの出力は同じディレクトリの配下にあります。旧CLIの出力と終了コードは今回の3.0.0で再現しています。旧CLIの起動票には入力ハッシュ欄がありません。凍結調査アーカイブに保存された同じ実行ディレクトリから、入力・起動票・両出力を11バッチ分回収し、再観測用入力と公開3.0.0の出力に原バイトで照合しました。[回収元とSHA-256](frozen-input-recovery.json)を参照してください。計算結果・評価順序、または存在しないスプライトに対する戻り値と続行を比較しています。

保存結果の確認は調査ZIPを展開し、ルートで `python -I -B evidence/invocation-paired-23/verify.py` を実行してください。

# Fixed-input runs for 23 cases with archived CLI invocation records

The retained ERB and configuration are pinned by the archived native receipts. We ran Native Emuera, PyEmuera 3.0.0, and PyEmuera 3.1.0.dev1 on Windows. The directory includes the case observations, inputs for 11 invocations, and raw engine outputs. PyEmuera 3.0.0 reproduced the archived CLI streams and exit codes. The historical CLI receipts did not include input hashes. The [frozen input recovery record](frozen-input-recovery.json) identifies inputs, receipts, and raw streams from the same archived run directories for all eleven batches. The inputs and public 3.0.0 streams match the retained replay files byte for byte. The comparison covers numeric results and evaluation order, or return values and continuation for missing sprites.

To validate the saved files, extract the survey ZIP and run `python -I -B evidence/invocation-paired-23/verify.py` from its root.


## Windowsでの再実行 / Rerun on Windows

```text
python -I -B evidence/invocation-paired-23/replay.py SURVEY_ZIP NATIVE_EXE PYEMUERA_3_0_PYZ CANDIDATE_PYZ SHARED_LOCK_DIRECTORY NEW_OUTPUT_DIRECTORY --survey-sha256 SURVEY_ZIP_SHA256
```

指定するエンジンは `index.json` のSHA-256と一致するファイルです。既存の検証プロセスと同じ共有ロック用ディレクトリを指定してください。本家は隔離デスクトップで動作し、キー入力を送りません。

Use the engine binaries identified by SHA-256 in `index.json`. Use the same shared lock directory as other local runs. Native Emuera runs on an isolated desktop without injected keyboard input.
