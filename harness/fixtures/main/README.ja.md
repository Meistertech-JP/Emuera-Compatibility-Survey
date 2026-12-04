# 主2,898件の再生入力

調査ツリーのルートから起動します。既定では、同じ条件に結び付いた本家Emuera 1.824+v24の保存観測と比較します。以下の起動キー、制御条件、終了コード集計は、`--mode versions` で利用する従来の版間比較の記録です。[比較モードの説明](../../playlists/README.ja.md)

```console
python -B tools/replay_survey.py main --mode versions --engine ../engines/candidate.pyz --output ../replay-results/versions
```

`--case ID` でケースを絞ると、そのケースに対応する元条件と制御も選ばれる。既定は4並列、各プロセスの制限時間は30秒。`--jobs` と `--timeout` で変更できる。結果フォルダーは新規に作成する。

- [playlist.zip](playlist.zip) の `plan.json` が全IDと起動キーの対応、実引数、Pythonオプション、標準入力、初期ファイル・空ディレクトリ、保存基準を持つ。`inputs/` と `baseline/` のメンバー名は原バイトの SHA-256。固定済み3.1.0の pyz は `0774be7754c861ad67930548a8cbb3746b7a41dfa7b12a362f9928b770ac9d1c`。
- 主2,301条件、時刻・乱数の制御6条件を再生する。各プロセスには新しいゲームフォルダーを作り、Windows原票で最初に作成した `CSV` と、設定・セーブ・テープなどの有無を再現する。
- `runs.jsonl` が終了コード、終了理由、標準出力・標準エラー、書き込み・削除、ディレクトリ、比較区分を記録する。実測したバイト列は `blobs/` に保存する。`cases.jsonl` はケースごとの割り当てと過去の観測範囲を保持する。終了コード1・2、停止位置までの観測、共有fixtureの一致もそれぞれの範囲で読む。
- `summary.json` は元条件と制御を別々に集計する。時計・乱数の既知差は、元条件の差が保存された項目・行の形式に収まり、対応する制御も一致した場合に `controlled_variations` に入る。未説明差、実行中断、ランナーエラーは `requires_review` に残り、CLIは非零で終了する。

実測ZIPからの取り込みは [import_record.py](import_record.py) が行う。`python -B harness/fixtures/main/import_record.py 新規ZIPパス` で再構成できる。通常の再生は `harness/playlists/main.py` と、このディレクトリの `playlist.zip` を読み込む。
既定の本家比較では [recovered.jsonl](recovered.jsonl) も読み込みます。元ログで同一性を確認できたヘッダーを補い、元の版間比較で使用した `playlist.zip` と実行結果は保存します。入力を補った条件には別の識別子を付けます。以前の入力で取得した保存出力は、この条件の候補出力には使いません。
