# PyEmuera 3.5.0 の再生手順

[English](../en/replay-350.md) ・ [引継ぎ検査](compatibility-baseline.md) ・ [既存の再生リスト](../../harness/playlists/README.ja.md)

[TWAITZERO01 の実測と本家の対照記録](../../evidence/twaitzero01-350/README.ja.md)。時間0・フラグ1では通常のEnterで復帰しない。3.5.0の登録済み観測記録は以下から参照できます。

本家 Emuera 1.824+v24 の保存観測との比較では、CPython と PyPy のそれぞれで、主シナリオ2,898件のうち Windows は全件が所定の範囲で一致し、Linux は2,888件が一致、10件が環境固有差でした。公開前のビルド（pyz `353945e4…`）で主シナリオのうち表示・入力に関わる114件を再確認し、その他は実行経路が変わっていない既存の観測を引き継ぎました。Windows の長押し4件は、隔離した Tk 画面でキー状態を再現した結果です。

製品固有の正式回帰は CPython で実施し、別に集計しました。4,423件のうち、Windows は4,413件が合格、10件が対象外、Linux は4,393件が合格、30件が対象外で、失敗・エラーは両環境とも0件でした。

[版別登録記録](../../compatibility/release-history.html)・[正式回帰の証拠ZIP](../../evidence/version-comparison-3.5.0/2e3f3d6af714835d45b919089637f5d019e8588c9d2cae9bb58b03f6d81ae572/receipts.zip)

[実行スクリプト](../../tools/replay_350.py) は現在の OS と Python で動く。同一の `PyEmuera.pyz` を各 OS に用意し、Survey ルートから実行する。下記は pyz が Survey ディレクトリの隣にある場合の例。出力先は毎回新規の作業ディレクトリとする。各 OS の CPython と PyPy では別の出力先を使う。Linux は隔離ゲストのローカルファイルシステムで実行し、完了後に結果を回収する。

```sh
python -B -X utf8 tools/replay_350.py --plan --output ../plan
python -B -X utf8 tools/replay_350.py --engine ../PyEmuera.pyz --output ../windows-cpython
pypy3 -B -X utf8 tools/replay_350.py --engine ../PyEmuera.pyz --output ../windows-pypy
python3 -B -X utf8 tools/replay_350.py --engine ../PyEmuera.pyz --output ../linux-cpython
pypy3 -B -X utf8 tools/replay_350.py --engine ../PyEmuera.pyz --output ../linux-pypy
```

`--plan` は保存票と条件を検査するだけ。少数試行は `--case ABS01 --case COLON_FATAL_CHAR1_EXCESS --case SUP_LABEL_AT_EMPTY_NO_20261115` のように ID を指定する。対応する後継 ID と、同じ観測器で実行するログ衝突・待機スキップの組は自動で選ぶ。指定なしで主 2,898、構文 114、補助 83 モードを処理する。既定は `--jobs 4 --timeout 30`。各回の製品・Survey コミット、pyz の SHA-256 と環境を固定し、結果の SHA-256 と照合する。

## 結果の読み方

- **本家**　各リストの `cases.jsonl` と `summary.json` は既存の `replay_survey.py --mode compatibility` の出力。標準入出力・診断・停止時選択値等は元の条件キーを使う。端末の未確認を別経路の一致で書き換えない。本家 exe の起動、実 GUI 操作、外部通信は行わない。
- **退行検出**　リスト別の `vs-3.2.0.jsonl` では同じ OS・ID・条件キーで終了状態と保存ストリームのサイズ・SHA-256 を比較する。[主の再比較](../../evidence/native-v24/main-review06/summary.json)、[構文](../../evidence/native-v24/syntax-diagnostics-review05/latest-replay.json)、[補助の最終追試](../../evidence/native-v24/playlist-replays-review05/supplemental.json) は 3.2.0 候補 `15eca211…` の CPython 実測。配布版 `091f916d…` や PyPy の旧実測とは区別する。`--mode versions` の既定は 3.1.0。旧版だけとの一致を本家判定に使わない。
- **集計**　ルートの `summary.json` の `native_alerts` は端末の判定変化・実行不能、`version_changes` は原バイト・終了状態の差。`raw_changes_with_same_analysis_checks` は原票差のうち解析ログの正規化済み比較項目が同じ ID。非公開ストリームはハッシュのみで比較できる。パス、版表示、時刻の差を自動で除外しない。
- **終了値**　0 は計画生成または比較上の新規警告なし、1 は差異・実行不能・追加照合の不成立、2 は入力・実行器・整合性エラー。既存実行器が未確認で 1 を返しても次のリストへ進む。ルートの集計がない回は未完了。終了値 0 でも P6 の受入は別に判断する。

## 追加観測を選ぶ

`followups.jsonl` は[固定222件](../../evidence/version-comparison-3.2.0/review-05-03f8e194/m3-case-review.jsonl)と[補完684件](../../evidence/native-v24/main-review06/README.ja.md)の和集合803 ID。重複103件では両方の記録を保持する。`terminal_unverified`、`fixed_222`、`review_684` は過去の記録。`route` は確認先の目安とし、個別の原票・入力・制限を優先する。

| 過去の端末判定 | 件数 | action と今回の確認 |
|---|---:|---|
| 未確認 | 131 | `separate_check`。下記の範囲を自動照合 |
| 未確認 | 223 | `confirm_additional_condition`。実 Tk の表示・入力107、ポインター4、診断や入力48、待機・履歴・時間32、保存19、停止時状態・乱数13 |
| 一致 | 22 | `confirm_additional_condition`。描画状態14、デバッグ画面3、保存後の txt07.txt 4、修正版 CONVERT 条件1 |
| 一致 | 102 | `check_observation_coverage`。固定票の対象後の値、引数評価、診断、停止直前の作用等を今回の個別チェックと照合し、足りない点を追試 |
| 一致 | 325 | `terminal`。同じ主条件で再生し、差異・観測不足があれば個別確認 |

`additional.jsonl` は末尾入力前18、入力または QUIT 観測44、警告行を元位置に戻す QUIT 観測14、後継43、実時計9、ログ衝突・待機スキップ2、強制待機1の結果。後継43件中5件は未呼出本体を明示的に呼ぶ派生条件も検査する。時計は各走行の時間区間で検査する。ログ衝突・スキップは保存観測器の条件と旧実測の比較。`TWAITZERO01` の通常再生が時間切れでもその票を残し、空入力・Enter での待機を専用観測器で別に確認する。JSONL の終了要求は別途必要。

変更された GUI・入力・VM に関わる経路は候補で確認する。まず同じ条件の今回の出力を照合し、不足分だけ元の補完条件で再実行する。継承時は対象コード・資産の同一性、設定、処理系、観測範囲と参照先を記す。実 Tk は隔離環境で実施する。[座標用実行器](../../evidence/native-v24/main-review06/pointer-replay/README.ja.md) は旧 pyz 固定で、Windows では本家も起動するため自動実行しない。環境差10件は記録した字体・幅等を再確認し、色・座標・合成や操作の差へ適用しない。補完しても本家観測が足りない場合だけ再観測を検討する。

## 保存済みの観測範囲を追試する

上記の実行先を `../run` とした例です。主試験と同じ Python、OS、pyz を使い、出力先はすべて別にします。

```sh
python -B -X utf8 tools/observe_350_readback.py --engine ../PyEmuera.pyz --main ../run/main --output ../readback
python -B -X utf8 tools/observe_350_input.py --engine ../PyEmuera.pyz --followups ../run/followups.jsonl --main ../run/main --output ../input
python -B -X utf8 tools/observe_350_state.py --engine ../PyEmuera.pyz --followups ../run/followups.jsonl --output ../state
python -B -X utf8 tools/observe_350_tk.py --engine ../PyEmuera.pyz --followups ../run/followups.jsonl --output ../tk
```

最初のコマンドは主試験の記録から102件を再照合します。続く3つは入力・待機80件、保存・停止時の状態など51件、Tk 114件を扱います。これらは既存ケースの観測点を補うための試験です。判定の単位はケースIDと入力条件です。

Tk の試験は専用環境で実施してください。Linux では隔離した Xvfb の画面を `DISPLAY` に設定します。長押しには Xvfb の `-displayfd` と `libXtst.so.6` も必要です。Windows では通常の再生器からキーボードに入力を送りません。長押し4件は実際に専用画面で押下・解放を確認した場合に限って、別の観測として扱います。

`TWAITZERO01` は自然終了を期待しません。保存観測器の1.5秒には処理系の起動時間が含まれます。待機直前の出力に届かなければ未確認のまま残し、別の試行で同じ入力と照合条件を使ってください。Linux の PyPy では観測器の作業コピーで、入力を渡す `communicate` の上限だけを8秒に延長し、両入力で本家の待機直前の出力とホストによる打ち切りを確認しました。

## 親の製品正式回帰との接続

保存 ID は `python -B -X utf8 tools/replay_survey.py regression --mode evidence` で照会できる。親が両 OS の CPython で得た release 結果の `pyz_sha256` を同じ OS のルート集計の `engine_sha256` と突き合わせる。`results` のキーを保存 4,290 ID と照合し、追加 ID、欠落、FAIL、ERROR、SKIP 理由を別集計する。[旧版の登録済み索引](../../harness/fixtures/regression/README.ja.md) を新候補に流用しない。製品固有の回帰・翻訳・GUI 設定は本家正本に追加しない。
