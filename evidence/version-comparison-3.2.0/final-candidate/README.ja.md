# PyEmuera 3.2.0 公開前最終候補の再生結果

[English](README.md)

共通のpyz SHA-256は `2747acdd6dc15bd4081c2a66c6bef67c40e62cd5be187631e14047d8ddbf00e2` です。4リストを実行した初回ソースZIPは `3fe1b9b9ceb0ff0ff2b7a144d5551583afd4706e8e41bef7b9a4210907e5b9b9`、参照GUIツリーは `6a7711ebb6081386faf9e6cf6f4d0cb88e86eeb032e69264da7a89346ab70e30` です。利用文書を更新した中間ソースZIPは `2cedefa1a9aacdcea7f3e2357e48b8d894fdc0e62f935b65e7713c7ff8d2dc12` です。ホバー是正後の配布ソースZIPは `54989d33c4d6e2abce7dfc6e10723113d0b4436a9fcfddb4cf9d08c32a41a734`、参照GUIツリーは `fcc2fa4bbcf233ec370ee937e25e4eb381f9d015b875e65dbddefb52c2204132` です。通常の `regression --engine` はこの配布ソースの4,057ファイルを復元します。旧クリック入力候補4,071件と固定候補4,098件は別のpyzです。

主シナリオは保存済みの3.1.0と照合しました。構文・補助試験は、旧比較で両版の対応を確認した保存値と照合しました。正式回帰は同じIDの3.1.0実測結果と比較しています。

| 再生リスト | 件数 | 実測 |
| --- | ---: | --- |
| main | 2,898 | 2,301条件＋固定対照6条件。未説明 0条件 |
| regression | 4,098 | PASS / SKIP / FAIL / ERROR = 4085 / 8 / 2 / 3。3.1.0と共通の3,925 IDのうち判定変更は1件 |
| syntax | 114 | 保存値との差異 0件 |
| supplemental | 83 | 保存値と一致 83モード |

[ケース別結果と各SHA](summary.json)・[主シナリオ](main.jsonl)・[条件別の出力](main-runs.jsonl)・[正式回帰](regression.jsonl)・[構文](syntax.jsonl)・[補助モード](supplemental.jsonl)

主シナリオの出力はSHA-256で参照できます。`main-runs.jsonl` の各SHAを `bytes/<SHA>` として [今回の追加バイト](main-outputs.zip) または [以前の保存バイト](../executions.zip) から取得してください。構文のストリームとログは[収録ZIP](syntax-captures.zip)にあります。補助モードの観測テキストは改行とゲーム一時フォルダー名を正規化し、原票のSHAを併記しました。正式回帰は製品原票からID・判定・SKIP理由を抽出しています。

初回の正式回帰はID別の初回判定を保持します。不透明なCBGとHTMLタイトルが重なる座標でHTMLが優先された不具合をGUI側で是正し、影響範囲の既存6 IDがすべてPASSしました。α=0の透明画素は別条件で1件PASSしました。11本の実バリアントと画像デモ1本、ボタン消去の測定は初回GUIで取得しています。 初回ソースの対象別再検査（実行順）: test_jsonl_api.JsonlApi.test_interrupt_during_wait_is_not_a_successful_result PASS、test_jsonl_v2_process.SessionProcess.test_attach_two_screens_inputs_and_eof PASS、test_jsonl_v2_process.SessionProcess.test_scoped_reload_preserves_caller_wait_and_reboot_replaces_vm PASS、test_reference_gui_animation.AnimationPresentation.test_ordinary_hidden_and_shown_countdown_in_both_redraw_modes PASS. [初回例外と個別の再検査](initial-failures.json)・[GUI観測](gui.jsonl)・[ホバー追試原票と実窓画像](PyEmuera-3.2.0-tooltip-evidence.zip)・[日本語閲覧画面](../../../docs/survey-browser.html#gui)

129組の独立CLI比較について、113条件は独自タイトル、15条件は直接エントリー、1条件は登録観測用です。参照GUIや翻訳を呼ばず、変更対象の既定タイトル・マクロ入力も使いません。保存済み1,103オブジェクトをSHAで照合し、当時の観測として継承しました。

主シナリオ222件は対象処理後の値が未確認です。129組の独立追試と旧参照GUIの9条件には当時のビルドと保存日時を使います。[既存の比較](../README.ja.md)
