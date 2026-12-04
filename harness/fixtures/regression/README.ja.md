# PyEmuera 正式release回帰の再生

[English](README.md)

サーベイのルートで、Python 3.11以降と対象版の正式な `PyEmuera.pyz` を用意して実行する。Pythonの外部パッケージ、製品ソースZIP、Gitチェックアウトの追加は不要。出力先には存在しないディレクトリを指定する。

```text
python -B harness/playlists/regression.py --engine path/to/PyEmuera.pyz --output work/release-run
python -B harness/playlists/regression.py --engine path/to/3.2.0/PyEmuera.pyz --baseline path/to/3.1.0/PyEmuera.pyz --output work/release-pair
```

| 正式版・候補 | pyzのSHA-256 | 正式releaseのID数 | ID一覧 |
|---|---|---:|---|
| 3.1.0 | `0774be7754c861ad67930548a8cbb3746b7a41dfa7b12a362f9928b770ac9d1c` | 3,925 | [3.1.0.json](../../../cases/regression-inventories/3.1.0.json) |
| 3.2.0 クリック入力修正候補 | `2e06e83a32eb12425c58f04f552d41ec2a02de3eb7ada7079168f59616d32bca` | 4,071 | [3.2.0.json](../../../cases/regression-inventories/3.2.0.json) |
| 3.2.0 前回ホバー是正候補 | `2747acdd6dc15bd4081c2a66c6bef67c40e62cd5be187631e14047d8ddbf00e2` | 4,098 | [前回候補のID](../../../cases/regression-inventories/3.2.0-source-54989d33c4d6e2abce7dfc6e10723113d0b4436a9fcfddb4cf9d08c32a41a734.json) |
| 3.2.0 描画資源・ステータス是正候補 | `5206bbd71de1d4c10fa2d7a091d0136f0bf3b21bacc041c5618450d325f55cfa` | 4,098 | [配布候補のID](../../../cases/regression-inventories/3.2.0-5206bbd71de1d4c10fa2d7a091d0136f0bf3b21bacc041c5618450d325f55cfa.json) |

3.1.0の正式releaseは発見対象3,947 IDのうち3,925 ID。クリック入力修正候補はそのrelease集合に公式追加原票の146 IDを加えた4,071 IDで、発見対象は4,093 ID。前回・今回の候補は追加173件を含む4,098 ID、発見対象は4,120 ID。各版ともcharacterization専用22 IDは別suiteに属する。先行のサーベイ連携312試験は両版のreleaseに含まれ、この312件を除いた正式回帰は3.1.0で3,613件、旧候補で3,759件、公開前最終候補で3,786件。

## 実行条件と結果

完全なSHA-256で版を選び、対応する正式ソースのファイルを `--output` 内の `stage/` に復元する。渡されたpyzを照合して `stage/PyEmuera.pyz` に置き、ソース起動用の `pyemuera/*.py` も同版のpyz内のバイトと照合する。正式ランナー `tools/run_final_tests_r47.py` をその版の `--suite release` で実行する。製品がバッチ起動やビルドを検査する個別試験では、公式テストが同版のステージからテスト専用ランチャーや試験用アーカイブを作る。

未登録のSHAでは試験を開始しない。既存の出力ディレクトリは上書きしない。実行中は `official.log`、起動時の問題は `runner.stderr` を参照する。中断後の再実行には新しい出力先を指定する。

- `cases.jsonl` に正式なIDごとの `test_id` と `outcome`（PASS・FAIL・ERROR・SKIP）を記録する。失敗の詳細、失敗したsubtest、skip理由は原票に従う。
- `summary.json` に版・pyz SHA・原ソースZIPと正式ランナーのSHA、実行ID数、判定内訳、skipのIDと理由、経過時間を記録する。`official.json` と `official.log` は製品ランナーが出力した原記録。終了コードは正式試験の成否を反映する。
- `--baseline` には比較したいもう一方の正式pyzを渡す。比較側の記録は `baseline/` に置く。`comparison.json` には共通IDの判定変化、片方の版だけに存在するIDを分けて記録する。両者に同じSHAを指定した場合は、その呼び出しで得た同一の全件結果を使う。
- Windowsの実窓試験にはTkを備えたPythonとGUIを利用できるセッションが必要。一部の試験はローカルのループバックHTTPサーバーを起動する。skipはプラットフォームと利用可能な機能で変わる。WindowsのPOSIX疑似端末試験、非Windowsのcmd・Win32描画試験、シンボリックリンクを作れない環境などは正式試験が理由を返す。追加の本家実行を要するopt-in試験は通常条件ではskipする。skipは成功数に含めない。経過時間は受入環境での実行記録として扱う。

## 収録元とライセンス

入力は製品の配布用ソースZIPに含まれるバイトから作った。両版に共通な3,910パスを共有し、各版の差分パスと同一内容の参照を [layout.json](layout.json) にまとめた。共通資産にはサーベイ同梱の [regression-baseline.zip](../../../cases/regression-baseline.zip) と利用者指定のpyz内のメンバーも使用する。残る内容は [objects.zip](objects.zip) にSHA-256ごとに1回だけ収めた。元の権利表示は両版でバイトが一致するため、共通の [LICENSE](notices/3.1.0/LICENSE)、[第三者権利表記](notices/3.1.0/THIRD_PARTY_NOTICES.md)、[Microsoft NLSに関する表記](notices/3.1.0/THIRD_PARTY_MS_NLS_NOTICE_ja.md)、[Emuera1824](notices/3.1.0/licenses/Emuera1824.txt)、[Microsoft Reference Source MIT](notices/3.1.0/licenses/MICROSOFT_REFERENCE_SOURCE_MIT.txt)、[Unicode License v3](notices/3.1.0/licenses/UNICODE_LICENSE_V3.txt) を収録した。

| ソースZIP | SHA-256 |
|---|---|
| PyEmuera-3.1.0-source.zip | `0ed9d302943f85d6b09d87e3a9087ddd44a346082c7b8583c8cadd0c3fbf20b6` |
| PyEmuera-3.2.0-source.zip | `16ad19e0537d03708159fe96b97581b17a641c95075df2c0573cf72bef37fa5f` |

保守時は両ソースZIPを順に [build_assets.py](build_assets.py) に渡せば資産とID一覧を再生成できる。通常の再生は先頭のCLIだけで完結する。

## 共通ランチャーからの参照

[ケース索引](../../../cases/regression-inventories/index.json) のスキーマは `pyemuera.release-inventories.v1`。`engines[sha256]` から `version`、`count`、`inventory`、`inventory_sha256` を取得できる。`inventory` は索引と同じディレクトリ内のファイル名。各版の `pyemuera.release-inventory.v1` は、整列済みの全正式IDを `test_ids` に持つ。

## 同じ版番号の候補を追加する場合

製品で固定したソースZIPと両SHAを使います。製品の正式IDはそのZIPに収録されたrelease原票から読み取ります。既存のビルドと共有できる入力を再利用し、差分を候補専用ZIPに収録します。配布したpyzとSurveyで再生できます。

```console
python -B harness/fixtures/regression/add_candidate.py ../engines/PyEmuera-3.2.0-source.zip --source-sha256 SOURCE_SHA256 --pyz-sha256 PYZ_SHA256
```

同一pyzのGUI是正では、現在のソースZIPのSHA-256を `--supersedes` に渡して登録します。通常の `regression --engine` は是正後のソースを復元します。初回全件のID一覧と復元資産は索引の `previous_sources` で実測時のソースSHAから辿れます。復元だけを確かめるには `--restore-only` を追加してください。

旧pyz `2747acdd…` で当時の初回全件を再現する場合は `--source-sha256 3fe1b9b9ceb0ff0ff2b7a144d5551583afd4706e8e41bef7b9a4210907e5b9b9` を指定します。
