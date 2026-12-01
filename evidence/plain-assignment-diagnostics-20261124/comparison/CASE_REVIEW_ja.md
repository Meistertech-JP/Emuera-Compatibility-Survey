# 通常代入・文字列式代入・互換代入の比較（167）

数値=/==、文字列式のapostrophe-equals、FORM文字列=/==、空文字の計7観測。本家2回と公開pyzのemuera.logは原バイト一致。入力ERB/config同一、Pyは実行前後のSHAを記録。

右辺ヘルパー→書込先添字の順（21）で各1回評価。値と隣接要素の初期値99/OTHERを維持。全実行DONE到達。

本家LogicalLineParser:470-475は代入行の==に警告し通常代入へ変換。Py stderrには該当2行の警告あり。本家のGUI警告文は未取得なので、ログ原バイト一致をロード警告の厳密一致へ拡張しない。

演算子台帳の=/apostrophe-equalsは代入トークンとしての実行証拠。式の中に自由に置ける二項演算子であるとは主張しない。

Seven scalar/indexed plain assignment observations: numeric =/==, string expression apostrophe-equals, raw FORM string =/==, empty string. Assignment-token role for operator-ledger =/apostrophe-equals only, not expression-operator support. No invalid context, conversion, vector assignment, overflow or failure/write timing. The emuera.log raw equality excludes loading diagnostics: Native warning text on screen was not captured; Py has two == warnings in stderr. Native alive after5s then helper-terminated; natural exit unobserved.

隔離デスクトップ、キー送信・スクリーンショットなし。製品コード・公開原本は変更しない。
