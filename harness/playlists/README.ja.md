# 再生リスト

Survey 1.4.0 での PyEmuera 3.6.0の製品試験は[回帰資産の復元手順](../fixtures/regression/README.ja.md)から実行できます。本家の期待値は変更していません。

[English](README.md) · [サーベイのトップ](../../README.ja.md)

Survey 1.3.0 に登録した PyEmuera 3.5.0 の [正式回帰の復元手順](../fixtures/regression/README.ja.md) と [本家との比較記録](../../docs/ja/results.md) を参照してください。

## 端末で未確認のケースを調べる

次のコマンドはゲームを起動しません。`native_playlist_replay` の `platforms` は端末出力の初回比較です。追加照合した 684 件では、同じ出力の再比較を `current_recomparison.platforms` に、実 GUI なども含む判定と確認範囲を `observation_followup` の `result` と `scope_ja` に記録しています。ケースによっては `registered_followups` も参照してください。画面からは主シナリオで同じ ID を検索し、「本家を基準にした両OSの再生結果」を開きます。

```console
python -B -X utf8 tools/replay_survey.py main --mode evidence --case UIQUERY237_mousex_expr_normal
```

## 再生の範囲

配布版の pyz（`091f916d…`）と実測した pyz（`72db8900…`）は、[製品回帰用の索引と復元手順](../fixtures/regression/README.ja.md)で区別できます。両 OS の一括実行でスキップした本家表示比較 1 件は、Windows の隔離環境で個別に合格しました。

PyEmuera 3.2.0の正式回帰IDは4,290件で、完全なpyz SHA-256により対象を選びます。実測ビルド `72db890058df19c6b98e8571809231c1b1691dc6b86bbe04413088067ead0ea6` はWindowsで4,279 PASS・11 SKIP、Linuxで4,263 PASS・27 SKIP、両OSともFAIL・ERROR 0件でした。[実測ビルドの正式結果とSKIP理由](../../evidence/version-comparison-3.2.0/review06-c28255cc-formal/summary.json)・[ID索引](../../cases/regression-inventories/index.json)

主シナリオ2,898件の**保存した端末出力の再比較**では、2,544件が一致し、この経路では354件が未確認でした。GUIや停止時状態など別経路の観測も合わせ、2,898件すべてで必要な有限範囲の確認を完了しています。保存出力の再比較で全件一致したという意味ではありません。ケースと根拠は[追加観測の記録](../../evidence/native-v24/main-review06/README.ja.md)を参照してください。以前の再生原票も歴史資料として残しています。

本家互換モードの `summary.json` には、比較に使った本家期待値、比較器、選択したケースと入力条件のSHA-256が `replay_inputs` に入ります。指定した実行体を起動したか、保存済み出力を読んだかも確認できます。`comparison_host` は比較器を動かしたOSとPythonです。

[主シナリオ199件の停止診断](../../evidence/native-v24/main-stop-diagnostics-review05/README.ja.md)では、WindowsとLinuxで照合した停止位置・診断本文と、出力まで確認できた範囲を参照できます。

調査リポジトリのルートで、実行したいリスト名、PyEmueraの実行ファイル、新しい結果フォルダーを指定します。次の例ではエンジンをリポジトリの隣の `engines`、結果を `replay-results` に置きます。パスは実際の配置に合わせてください。

本家互換モードと本家再観測モードの実行用fixtureは、OSの一時フォルダーに展開します。保存するログと比較票は `--output` に書き出します。

| リスト | まとめて実行する範囲 |
| --- | --- |
| `main` | 主シナリオ2,898件。ERB・設定・入力が共通のケースは同じ実行を参照します。停止位置までの観測や共有fixtureを含みます。 |
| `regression` | pyzの完全なSHA-256に対応する正式IDとfixtureを使います。実測した3.2.0ビルドは4,290 IDです。以前のビルドには別の索引があります。`list` で実行ファイルと件数を確認してください。 |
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
| `--mode evidence` | エンジンを起動せず、保存済み観測と追補証拠を照会 |
| `regression` | PyEmuera製品固有の正式回帰 |

```console
python -B tools/replay_survey.py main --mode versions --engine ../engines/3.2.0.pyz --output ../replay-results/versions
python -B tools/replay_survey.py main --mode native --native ../engines/Emuera1824+v24.exe --lock-dir ../locks --case COVCONVERT03 --output ../replay-results/native
```

本家の再観測は、共用ロック用の既存フォルダーを指定し、起動後に原票を書き出せるケースで使います。補助試験の解析モードでは、fixture内のERBを本家の起動引数に渡し、`Analysis.log`を採取します。キー入力を必要とする条件には、調査時の専用ハーネスを使います。

## 本家との比較規則

[主シナリオ](../../cases/native-expectations/main.jsonl)、[構文](../../cases/native-expectations/syntax.jsonl)、[補助](../../cases/native-expectations/supplemental.jsonl)の期待値は、原票の相対パス・SHA-256・復号方式・行番号を指定します。CRLFはLFに揃え、空白・観測値・行順序は保持します。診断停止位置ではファイル名と行番号を照合します。診断理由には、本家の「エラー内容：」の後にある本文と、アダプターが取得した単一診断の本文をそのまま照合する規則があります。比較できる診断が得られない場合は未確認です。停止前の副作用は、対応する別の観測点で照合します。

`matched_scoped` は記載した観測範囲での一致です。原票の欠測、取得できない値、GUIの折り返し等で意味論差を確定できないテキスト差には `unverified` を使います。既定の比較に `--version-engine` を指定すると、その版も同じ本家の観測点と照合します。双方の本家比較が確定した場合に改善・退行を判定します。

公開済みのPyEmuera実行原票を現在の本家期待値と再比較するには、`--compatibility-capture-zip` と `--capture-platform windows` または `linux` を指定します。対象実行体のSHA-256、条件キー、各ストリームのハッシュを照合します。結果には観測を採取した環境と再比較を行った環境を記録します。

この保存例には採取時と同じ pyz（SHA-256 `15eca211905795ea83ad9b5cbb8303e1ded576e5d428d9fb68b5cb41b92fd3e3`）が必要です。配布版での新しい実行には、先頭の例を使ってください。

```console
python -B tools/replay_survey.py main --engine ../PyEmuera.pyz --compatibility-capture-zip evidence/native-v24/playlist-replays-review05/main-replays-f742fd56.zip --capture-platform linux --output ../replay-results/linux-recomparison
```

スプライト座標や値・評価順序のトレースでは、1回の出力が本家のログで複数行に折り返されることがあります。`logical_output_line` は、指定した開始マーカーが1回だけ現れ、本家に記録された隣接行、またはその全文字を順番どおり連結した1行と一致するかを調べます。末尾や行頭の空白も比較します。結果の `actual` からは、対象実行体が実際に出力した行を確認できます。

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

最新の保存記録はエンジンを起動せずに照会できます。対象IDを一覧するか、ケースを指定して観測範囲・原票のパスとSHA-256・JSONポインター・追補ケースを確認します。主シナリオでは本家比較に加えて別登録の追補観測も参照できます。そのため、既定再生で未確認でも追加の根拠が存在する場合があります。

```console
python -B -X utf8 tools/replay_survey.py main --mode evidence
python -B -X utf8 tools/replay_survey.py main --mode evidence --case CONVERT_EXPLORATORY_OUTPUTLOG_GATE_20261116
python -B -X utf8 tools/case_database.py query CONVERT_EXPLORATORY_OUTPUTLOG_GATE_20261116 --db ../survey.sqlite3
python -B -X utf8 tools/replay_survey.py regression --mode evidence --case test_assignment_v24_r2.AssignmentV24.test_array_all_sources_precede_one_destination_resolution
```

保存結果の照会は各再生リストの登録済み記録を表示します。製品正式回帰は選択した実測ビルドの記録を読み込みます。主シナリオでは追補証拠の出典として元の台帳行を示します。SQLiteでは旧結果もビルドSHA-256ごとに参照できます。通常の主再生では、該当する `cases.jsonl` の `saved_evidence.query_argv` に照会コマンドがあります。[主シナリオの追加観測記録](../../evidence/native-v24/main-review06/README.ja.md)で保存出力の再比較と追加観測を確認してください。

閲覧画面ではケースごとの保存済み本家比較と、別登録の追補証拠を確認します。「製品正式回帰 · 保存結果」では実測した4,290 IDから照会できます。`recorded_path_only` は当時の記録にある所在です。SQLiteを作成済みの場合は現在の資料から再構築してください。以前の集計はそれぞれのビルド識別子を持つ歴史資料です。

今後、新しい観測を登録する場合は[開発者向け手順](../../docs/ja/developers.md#観測を登録する)にある現在の記録形式と照合手順を使ってください。歴史的な証拠資料のフォルダー名や世代番号は、当時の記録を識別するもので、現在のケース履歴形式の説明ではありません。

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

以下は以前のPyEmuera 3.2.0ビルドの記録です。3つのソースアーカイブに共通するpyz SHA-256は `2747acdd6dc15bd4081c2a66c6bef67c40e62cd5be187631e14047d8ddbf00e2` です。4リストを最初に実行したソースZIPは `3fe1b9b9ceb0ff0ff2b7a144d5551583afd4706e8e41bef7b9a4210907e5b9b9`、参照GUIツリーは `6a7711ebb6081386faf9e6cf6f4d0cb88e86eeb032e69264da7a89346ab70e30` でした。案内文書更新後のソースZIPは `2cedefa1a9aacdcea7f3e2357e48b8d894fdc0e62f935b65e7713c7ff8d2dc12` です。ホバー修正後の配布ソースZIPは `54989d33c4d6e2abce7dfc6e10723113d0b4436a9fcfddb4cf9d08c32a41a734`、参照GUIツリーは `fcc2fa4bbcf233ec370ee937e25e4eb381f9d015b875e65dbddefb52c2204132` です。通常の `regression --engine` は同配布物の4,057ファイルを復元します。過去の4,071 IDと4,098 IDのビルドは、それぞれ別のpyzを使います。[以前の3.2.0配布物の再生結果](../../evidence/version-comparison-3.2.0/final-candidate/README.ja.md)

JSONLを使ってERBから観測できる値を取得する場合は、取得方法を記録します。互換性の判定には同じ条件で観測した本家の値を使用します。JSONLの通信仕様や翻訳設定ファイルの読み込みは製品正式回帰で確認します。本家と同じ操作で測った描画性能は、互換性の判定と区別して記録できます。

## 新しいpyzで局所追試を行う場合

`list` が示す件数は、そのpyzで利用できる再生対象の数です。4リストの全件実行には上の `--engine` と `--output` の例を使います。局所追試の記録にある各判定は、記載のpyz・製品ソース・試験条件で実行したものです。過去の全件判定を参照する際は、各リストの実測時のSHAと継承根拠を確認してください。[初回全件の原票](../../evidence/version-comparison-3.2.0/final-candidate/summary.json)・[初回例外と追試の別添](../../evidence/version-comparison-3.2.0/final-candidate/initial-failures.json)

主シナリオの既定比較では、[recovered.jsonl](../fixtures/main/recovered.jsonl) に登録した入力も使います。補ったファイルのSHA-256を照合し、元の入力とは別の条件IDで再生します。保存済みの版間比較は当時の入力を参照します。

外部のスカラー演算試験19件をWindowsで再生しました。17件は `6c2a940d` で各1条件の観測値が本家と一致し、このうち14件は第2条件が未確認です。GETNUMの2件は `42d69048` でCSVを元のファイル名に戻して再生し、`INPUT` に達するまでの4行が一致しました。この先の入力は記録されていません。[ケース別の結果と実行物のSHA-256](../../evidence/review05-external-scalar-subset/index.json)

## 配布版でマウス座標 4 件を再生する

[観測時の手順と派生 ERB](../../evidence/native-v24/main-review06/pointer-replay/README.ja.md)は実測版の SHA-256 に固定されています。配布版では、Survey の新しい展開先の隣に runtime ZIP を `PyEmuera-3.2.0-runtime` として展開します。以下を `../prepare_pointer.py` に保存し、Survey の展開先から実行します。配布版と元の指紋を照合し、作業用コピーの実行物指定だけを更新します。元の入力・本家の期待値は保持します。作業用コピーのある展開先はファイル集合の監査には使わないでください。

```python
from pathlib import Path
import hashlib, json, shutil

source = Path('evidence/native-v24/main-review06/pointer-replay')
dest = Path('harness/fixtures/main/pointer-local')
pyz = Path('../PyEmuera-3.2.0-runtime/PyEmuera.pyz')
pin = hashlib.sha256(pyz.read_bytes()).hexdigest()
if pin != '091f916d89ed7ba1d401739bf7c0fee962a1a17103fcac8c8f9c2f42a24018f0':
    raise ValueError('Unexpected release zipapp')
data = json.loads((source / 'index.json').read_bytes())
if data['product_sha256'] != '72db890058df19c6b98e8571809231c1b1691dc6b86bbe04413088067ead0ea6':
    raise ValueError('Unexpected historical index')
shutil.copytree(source, dest)
data['product_sha256'] = pin
(dest / 'index.json').write_text(json.dumps(data, indent=2), encoding='utf-8')
```

```console
python -B ../prepare_pointer.py
python -B -X utf8 harness/fixtures/main/pointer-local/replay.py --runtime ../PyEmuera-3.2.0-runtime --out ../pointer-results
```
