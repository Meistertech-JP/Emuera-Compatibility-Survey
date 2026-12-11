# 再生リスト

[English](README.md) · [サーベイのトップ](../../README.ja.md)

review-05候補 `59492793` では、WindowsとAlpine Linuxの正式回帰を同じpyzで実行しました。両OSで4,268 IDを照合し、失敗とエラーは0件でした。主シナリオは観測範囲で一致2,214件、差異0件、未確認684件で両OS同数です。構文114件と補助83モードはすべて観測範囲で一致しました。[本家基準の再生原票](../../evidence/native-v24/playlist-replays-review05/final-59492793.json) · [正式回帰原票とSKIP理由](../../evidence/version-comparison-3.2.0/review05-59492793-formal/summary.json)

本家互換モードの `summary.json` には、比較に使った本家期待値、比較器、選択したケースと入力条件のSHA-256が `replay_inputs` に入ります。候補を実行したか、保存済み出力を読んだかも確認できます。`comparison_host` は比較器を動かしたOSとPythonです。

[主シナリオ199件の停止診断](../../evidence/native-v24/main-stop-diagnostics-review05/README.ja.md)では、WindowsとLinuxで照合した停止位置・診断本文と、出力まで確認できた範囲を参照できます。

調査リポジトリのルートで、実行したいリスト名、PyEmueraの実行ファイル、新しい結果フォルダーを指定します。次の例ではエンジンをリポジトリの隣の `engines`、結果を `replay-results` に置きます。パスは実際の配置に合わせてください。

本家互換モードと本家再観測モードの実行用fixtureは、OSの一時フォルダーに展開します。保存するログと比較票は `--output` に書き出します。

| リスト | まとめて実行する範囲 |
| --- | --- |
| `main` | 主シナリオ2,898件。ERB・設定・入力が共通のケースは同じ実行を参照します。停止位置までの観測や共有fixtureを含みます。 |
| `regression` | 指定したpyzのSHA-256に対応する正式テストIDとfixtureを使います。3.1.0正式版は3,925件です。3.2.0はビルドによって対象IDが異なるので、`list` で実行するビルドの件数を確認してください。 |
| `syntax` | 主シナリオと別に登録された構文114件。構文エラーで停止するケースでは診断や停止位置が観測対象です。 |
| `supplemental` | 補助16項目の全83実行モード。静的調査や対応表など、独立した実行モードを持たない4項目も台帳から確認できます。 |

```console
python -B tools/replay_survey.py list
python -B tools/replay_survey.py main --engine ../engines/3.2.0.pyz --output ../replay-results/main
python -B tools/replay_survey.py regression --engine ../engines/3.2.0.pyz --output ../replay-results/regression
python -B tools/replay_survey.py syntax --engine ../engines/3.2.0.pyz --output ../replay-results/syntax
python -B tools/replay_survey.py supplemental --engine ../engines/3.2.0.pyz --output ../replay-results/supplemental
```

主シナリオ・構文・補助試験は、既定で **Emuera 1.824+v24の保存済み観測** と比較します。保存された観測は、同じfixtureと入力条件に結び付く場合に使用します。オプションは `python -B tools/replay_survey.py syntax --help` などで確認できます。

| 操作 | 比較・観測対象 |
| --- | --- |
| `--mode compatibility`（既定） | 同じ条件に結び付いた本家の保存観測 |
| `--mode native` | Windowsの隔離デスクトップで本家exeを実行し、取得できたログを保存 |
| `--mode versions` | 保存済みPyEmuera 3.1.0との版間比較。別版を実行する場合は `--baseline ../engines/3.1.0.pyz` のように指定 |
| `regression` | PyEmuera製品固有の正式回帰 |

```console
python -B tools/replay_survey.py main --mode versions --engine ../engines/3.2.0.pyz --output ../replay-results/versions
python -B tools/replay_survey.py main --mode native --native ../engines/Emuera1824+v24.exe --lock-dir ../locks --case COVCONVERT03 --output ../replay-results/native
```

本家の再観測は、共用ロック用の既存フォルダーを指定し、起動後に原票を書き出せるケースで使います。補助試験の解析モードでは、fixture内のERBを本家の起動引数に渡し、`Analysis.log`を採取します。キー入力を必要とする条件には、調査時の専用ハーネスを使います。

## 本家との比較規則

[主シナリオ](../../cases/native-expectations/main.jsonl)、[構文](../../cases/native-expectations/syntax.jsonl)、[補助](../../cases/native-expectations/supplemental.jsonl)の期待値は、原票の相対パス・SHA-256・復号方式・行番号を指定します。CRLFはLFに揃え、空白・観測値・行順序は保持します。診断停止位置ではファイル名と行番号を照合します。診断理由には、本家の「エラー内容：」の後にある本文と、アダプターが取得した単一診断の本文をそのまま照合する規則があります。比較できる診断が得られない場合は未確認です。停止前の副作用は、対応する別の観測点で照合します。

`matched_scoped` は記載した観測範囲での一致です。原票の欠測、取得できない値、GUIの折り返し等で意味論差を確定できないテキスト差には `unverified` を使います。既定の比較に `--version-engine` を指定すると、その版も同じ本家の観測点と照合します。双方の本家比較が確定した場合に改善・退行を判定します。

公開済みのPyEmuera実行原票を現在の本家期待値と再比較するには、`--compatibility-capture-zip` と `--capture-platform windows` または `linux` を指定します。候補のSHA-256、条件キー、各ストリームのハッシュを照合します。結果には観測を採取した環境と再比較を行った環境を記録します。

```console
python -B tools/replay_survey.py main --engine ../PyEmuera.pyz --compatibility-capture-zip evidence/native-v24/playlist-replays-review05/main-replays-f742fd56.zip --capture-platform linux --output ../replay-results/linux-recomparison
```

スプライト座標や値・評価順序のトレースでは、1回の出力が本家のログで複数行に折り返されることがあります。`logical_output_line` は、指定した開始マーカーが1回だけ現れ、本家に記録された隣接行、またはその全文字を順番どおり連結した1行と一致するかを調べます。末尾や行頭の空白も比較します。結果の `actual` からは、候補が実際に出力した行を確認できます。

符号付き64ビット整数の最小値を `-1` で除算・剰余演算するケースでは、本家が「予期しないエラー」の見出しに続けて出す算術オーバーフローの診断本文を照合します。スタックトレースは比較範囲外です。

CONVERTの `OUTPUTLOG` 停止とUnicodeの `STRLENU` 停止は、元の観測用ERBと修正版を別々の条件キーで照合します。元入力は停止前の出力と診断まで、修正版のCONVERTは基数1の拒否まで、修正版のUnicodeは4件の切り出しと完了マーカーまでを扱います。

補助24モードは、本家の保存ログ全行を比較します。解析の読み込み行と警告行では、検証コピーの絶対パスをfixture相対パスに揃えます。行順序・空白を保持し、CRLFからLFへ変換する際も追加のCRを保持します。分析ログを提供する別実装のアダプターには、ゲームルートからの相対パス `analysis_log` と `analysis_log_encoding` を指定できます。[原票の対応と再観測](../../evidence/native-v24/supplemental-analysis-review05/README.ja.md)

置換・行連結の出力、前処理・ラベルの警告、読み込み拒否、マクロの実行結果は、ケースごとに本家の保存観測と比較します。[両OSで再生した補助83モードのケース別記録](../../evidence/native-v24/supplemental-diagnostics-review05/README.ja.md)

構文の `#FUNCTION`・`#FUNCTIONS` のERH条件では、Nativeの警告にヘッダー読み込み中止行が続く場合、警告のファイル名と行番号をPyEmueraのERH指令拒否と照合します。診断文の一致、停止後の未出力状態、本家プロセスの自然終了はこの比較の観測範囲外です。

別の互換実装には `--adapter` でJSON定義を指定します。次の `argv` の例では `{engine}` が実行体、`{game}` がfixtureを展開したディレクトリ、`{arguments}` がfixtureの引数列です。カレントディレクトリは `{game}` で、標準入力に記録済みテープを渡します。固有の起動引数はランナーで対応付けます。

```json
{"argv":["/path/to/runner","{engine}","{game}","{arguments}"],"stdout_encoding":"utf-8"}
```

保存ログも公開するアダプターでは、ゲームルートからの相対パス `outputlog` と `outputlog_encoding` を指定できます。診断を比較する場合は `"diagnostics": "survey-json"` と、ゲームルートからの相対パス `"diagnostic_file"` を指定します。UTF-8のファイルに `{"stop":{"file":"MAIN.ERB","line":7,"message":"…"}}` の形式で、観測したERBまたはERHのファイル名、1始まりの行番号、診断文を記録します。診断文の空白はそのまま保持します。診断停止がなかったことを観測した場合は `{"stop":null}` を記録します。ファイルが出力されなければ診断は未確認です。実行結果に診断原票とそのSHA-256を記録します。同梱のPyEmuera用アダプターは標準エラーから診断を読み取ります。

本家の警告に対応するヘッダー読み込みの拒否では `"kind":"header_load"` を指定できます。本家で予期しない停止となる、参照先がない場合の例外や、負の次元を指定した `VARSIZE` の配列境界例外では `"kind":"unexpected_runtime"` を指定できます。観測した位置と診断文を記録します。通常の実行時エラーでは `kind` を省略します。

宣言のエラーでスクリプト実行前にERBの読み込みが停止した場合は `"kind":"erb_load"` を使い、診断のファイル名・行番号・理由を記録します。同梱のアダプターは宣言エラーを標準エラーから読み取ります。標準エラーに読み込み全体の停止が出る場合は、標準出力の個別の警告と照合します。

TRYJUMPFORM02で観測したスクリプト終端の診断は `{"stop":{"kind":"script_end","message":"予期しないスクリプト終端です"}}` で記録します。本家の原票には関数終端の見出しと理由があり、ファイル名・行番号はありません。

停止時の変数を確認するケースでは、アダプターの `selected_state_file` にゲームルートからの相対パスを指定します。このUTF-8のJSONファイルには `{"RESULT:0":777,"RESULTS:0":"SENTINEL"}` のように、ケースで指定した変数と整数または文字列の値を記録します。状態を観測できない場合はファイルを出力せず、未確認となります。同梱のPyEmuera用アダプターは、ERBのフレームが解放される前に値を読み取ります。[本家の原票と観測方法](../../evidence/native-v24/playlist-replays-review05/stopped-state/README.ja.md)

## 入力と保存済み結果

`review-05-current` では、追加観測222件のうち147件の既定主再生が、Windows・Linuxともに本家比較で `unverified` でした。次のコマンドで対象ID、または指定ケースの観測範囲・原票のパスとSHA-256・JSONポインター・後続ケースを確認できます。エンジンの起動は不要です。

```console
python -B -X utf8 tools/replay_survey.py main --mode evidence
python -B -X utf8 tools/replay_survey.py main --mode evidence --case CONVERT_EXPLORATORY_OUTPUTLOG_GATE_20261116
python -B -X utf8 tools/case_database.py query CONVERT_EXPLORATORY_OUTPUTLOG_GATE_20261116 --db ../survey.sqlite3
python -B -X utf8 tools/replay_survey.py regression --mode evidence --case test_assignment_v24_r2.AssignmentV24.test_array_all_sources_precede_one_destination_resolution
```

保存結果の照会と閲覧は、登録された最新世代の主・構文・補助・正式回帰を表示します。補完証拠の出典は元の台帳行を示し、SQLiteでは旧版もビルドのSHA-256で参照できます。通常の主再生では、該当する `cases.jsonl` の `saved_evidence.query_argv` に保存結果を開くコマンドが出ます。[両OSの実行結果と固定222件の判定](../../evidence/version-comparison-3.2.0/review-05-03f8e194/README.ja.md)

閲覧画面ではケースの「3.2.0 review-05 · WindowsとLinuxの結果」から「保存済みの補完証拠」を開きます。「製品正式回帰 · 保存結果」では正式試験IDで照会できます。`recorded_path_only` は当時の記録にある所在です。SQLiteを作成済みの場合は現在の資料で再構築してください。[旧主再生の集計](../../evidence/version-comparison-3.2.0/review-05-current/summary.json)

後続のレビューを登録する場合は、`evidence/version-comparison-3.2.0/review-05-<識別子>/` に `main.jsonl`・`syntax.jsonl`・`supplemental.jsonl`・`regression.jsonl` と対応する `native-expectations/` を置きます。`summary.json` に各台帳の件数とSHA-256、両OSの本家比較集計、登録済み製品のSHA-256、既存世代より大きい整数の `review_generation` を記録します。後続の最初は `2` です。原票とソースを Git のインデックスに登録した後、統合時に `python -B tools/update_survey.py --tracked --database ../survey.sqlite3` を実行します。

主シナリオをIDで指定すると、`native_playlist_replay` から再生リストの条件での比較票、`registered_followups` から実GUIなど別条件の観測記録を参照できます。`before_native_stop` は、保存済みの本家診断より前の出力を全行照合します。停止位置と理由は個別に照合します。

構文ケース、補助項目、補助モードは、それぞれのJSONLが正本です。モードから関連する補助項目をたどれます。ケースIDや版ごとの出力を調べるには、ブラウザで[サーベイ閲覧画面](../../docs/survey-browser.html)を開いてください。[構文ケース](../../cases/syntax.jsonl)・[補助項目](../../cases/supplemental-items.jsonl)・[補助モード](../../cases/supplemental-modes.jsonl)

SQLiteを作る場合は、リポジトリのルートで次を実行します。新しいJSON・JSONLから閲覧用HTMLとデータベースをまとめて再生成できます。[開発者向け手順](../../docs/ja/developers.md)

```console
python -B tools/update_survey.py --database ../survey.sqlite3
```

構文ケースの停止位置と版ごとの観測をSQLiteから取得する例です。

```console
python -B tools/case_database.py query GRAMMAR_ABS_BRACKET_20261116 --suite syntax --db ../survey.sqlite3 --json
```

正式回帰の再生にはPython 3.11以上と台帳に登録されたSHA-256のpyzを使用します。各版のIDと元のテストランナーを照合する手順は[正式回帰の説明](../fixtures/regression/README.ja.md)にあります。

同じ版番号のビルドが複数ある場合、`list` は版番号に各pyzの完全なSHA-256を付けて表示します。`--engine` には調べたいビルドの実ファイルを指定してください。

前回候補の記録です。当時の共通pyz SHA-256は `2747acdd6dc15bd4081c2a66c6bef67c40e62cd5be187631e14047d8ddbf00e2` です。4リストを実行した初回ソースZIPは `3fe1b9b9ceb0ff0ff2b7a144d5551583afd4706e8e41bef7b9a4210907e5b9b9`、参照GUIツリーは `6a7711ebb6081386faf9e6cf6f4d0cb88e86eeb032e69264da7a89346ab70e30` です。利用文書を更新した中間ソースZIPは `2cedefa1a9aacdcea7f3e2357e48b8d894fdc0e62f935b65e7713c7ff8d2dc12` です。ホバー是正後の配布ソースZIPは `54989d33c4d6e2abce7dfc6e10723113d0b4436a9fcfddb4cf9d08c32a41a734`、参照GUIツリーは `fcc2fa4bbcf233ec370ee937e25e4eb381f9d015b875e65dbddefb52c2204132` です。通常の `regression --engine` はこの配布ソースの4,057ファイルを復元します。旧クリック入力候補4,071件と固定候補4,098件は別のpyzです。 [PyEmuera 3.2.0 公開前最終候補の再生結果](../../evidence/version-comparison-3.2.0/final-candidate/README.ja.md)

JSONLを使ってERBから観測できる値を取得する場合は、取得方法を記録します。互換性の判定には同じ条件で観測した本家の値を使用します。JSONLの通信仕様や翻訳設定ファイルの読み込みは製品正式回帰で確認します。本家と同じ操作で測った描画性能は、互換性の判定と区別して記録できます。

## 新しいpyzで局所追試を行う場合

`list` が示す件数は、そのpyzで利用できる再生対象の数です。4リストの全件実行には上の `--engine` と `--output` の例を使います。局所追試の記録にある各判定は、記載のpyz・製品ソース・試験条件で実行したものです。過去の全件判定を参照する際は、各リストの実測時のSHAと継承根拠を確認してください。[初回全件の原票](../../evidence/version-comparison-3.2.0/final-candidate/summary.json)・[初回例外と追試の別添](../../evidence/version-comparison-3.2.0/final-candidate/initial-failures.json)

主シナリオの既定比較では、[recovered.jsonl](../fixtures/main/recovered.jsonl) に登録した入力も使います。補ったファイルのSHA-256を照合し、元の入力とは別の条件IDで再生します。保存済みの版間比較は当時の入力を参照します。

外部のスカラー演算試験19件をWindowsで再生しました。17件は `6c2a940d` で各1条件の観測値が本家と一致し、このうち14件は第2条件が未確認です。GETNUMの2件は `42d69048` でCSVを元のファイル名に戻して再生し、`INPUT` に達するまでの4行が一致しました。この先の入力は記録されていません。[ケース別の結果と実行物のSHA-256](../../evidence/review05-external-scalar-subset/index.json)
