# PyEmuera 3.2.0 描画資源・GUIステータス是正候補

[English](README.md)

配布pyzのSHA-256は `5206bbd71de1d4c10fa2d7a091d0136f0bf3b21bacc041c5618450d325f55cfa`、runtime ZIPは `34ca650999dbd2de9e1f5ed97d3892343e86765936f052c3356daf75279b0694`、source ZIPは `73b48c9fb7a76ab2bafe8553afc4ef564be5ea6dfe10d0737d9e2119ad5cdb6d` です。製品回帰はこのpyzから配布ソースの全4,058ファイルを復元し、正式4,098 IDを選択します。別枠22 IDはcharacterization用です。

参照GUIはv2の接続時に `asset_scope=viewport` を選びます。指定を省略した既存クライアントは `all` を使用します。配布版は、レイアウト中にインライン画像が消えた場合も扱います。GUIステータスの長文・診断は別の全文表示で確認できます。

主シナリオ2,898件（2,301条件と6対照）、構文114件、補助16項目・83モードは旧pyz `2747acdd6dc15bd4081c2a66c6bef67c40e62cd5be187631e14047d8ddbf00e2` の全件実測を継承しました。保存された起動引数にJSONL v2の選択は0件です。旧版から配布版で変わったpyzメンバーは167個中v2関連4モジュールです。

中間core `650b271ba4826222ef8f92a106331f95d370a04d5fa1cd3371b4846d87e0e0af` の正式4,098 ID全件は PASS / SKIP / FAIL / ERROR の順に 4089 / 8 / 0 / 1。製品試験ランナーの原票から直接取り込みました。この後に変更されたのはインライン画像を扱うv2の2モジュールです。 GUIの実窓操作後、strict replayの受信14通目で asset.created を期待し、host.request (font.measure) を受信したため1件がERRORでした。 同一GUI・同一試験で各1回直列に再検査した結果は中間650bでPASS、配布5206でPASSでした。

固定pyzの正式IDは重複なしで63件合格しました。関連試験46件、固定配布物の診断・実窓16件、中間coreで例外になった実窓IDの単独追試1件です。独立viewport試験5件も合格しました。独立5件は正式4,098件の外です。ステータスの実窓計測は日本語・英語各3条件。長文表示時の自然寸法は737×440のままで、全文確認・コピー操作の18条件を測定しました。ステータス追試のエンジンは旧 `2747acdd…`、その時点のGUIファイルは今回の配布ソースとSHAが一致しています。

- click経路でストーリー8ページを通過し、受理されたポインター入力は20回。通常演出、スキップ後、次の行動まで観測。診断0件。
- space経路でストーリー8ページを通過し、受理されたポインター入力は19回。通常演出、スキップ後、次の行動まで観測。診断0件。

実窓の性能計測は同梱プロトタイプをA、固定参照GUIをBとして A1→B1→B2→A2 の順に実施しました。入力から最初に完了画面を採取するまでの会話1→2ページは A1 861 ms, B1 2809 ms, B2 3022 ms, A2 925 ms、戦闘ターン1→2は A1 2677 ms, B1 14569 ms, B2 14171 ms, A2 2756 ms でした。各2回の値で、画面採取には45 ms以上の間隔があります。

[CLI継承のコード・引数・原票SHA](cli-inheritance.json)・[当時の全4リスト](../final-candidate/summary.json)・[初回例外5 IDと当時の再検査](../final-candidate/initial-failures.json)・[viewport追試](viewport-related.log)・[ステータス計測](status-geometry.json)・[固定版の試行別正式ID](frozen-product-runs.json)・[中間core全件](core-regression.jsonl)・[中間coreの集計と例外](core-regression-summary.json)・[今回の実測行](results.jsonl)・[実窓IDの両SHA直列比較](window-replay-pair.json)・[性能計測の条件と観測値](performance.json) · [battle-click](battle-click.json) · [battle-space](battle-space.json)
