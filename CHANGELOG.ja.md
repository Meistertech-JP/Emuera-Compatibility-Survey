# 変更履歴

[English](CHANGELOG.md)

## 1.4.0

PyEmuera 3.6.0 の公開版と実測版を登録し、測定原票に対応する版別履歴と復元用の差分を追加しました。

本家 Emuera 1.824+v24 の保存観測と照合した主シナリオは 2,898 件です。CPython・PyPy ともに Windows では全件、Alpine Linux では 2,896 件が所定範囲で一致しました。前版で Linux の環境差となった 10 件を実際の Tk で再確認し、Arial に関する 2 件が残りました。所定範囲の未確認は 0 件です。以前の観測を含む集計で、実測版で別途再確認した 31 条件は加算していません。

PyEmuera 固有の正式回帰は別集計です。4,461 件のうち Windows では 4,451 件合格・10 件対象外、Linux では 4,431 件合格・30 件対象外で、失敗とエラーはありません。公開版は実行コード、仕様、試験資産が実測版と同一のため、実測結果を引き継いでいます。

[版別履歴](compatibility/release-history.html) で本家との照合結果と製品試験を切り替えられます。[製品回帰の復元手順](harness/fixtures/regression/README.ja.md) · [PyEmuera 3.6.0](https://github.com/Meistertech-JP/PyEmuera/releases/tag/v3.6.0)

## 1.3.0

PyEmuera 3.5.0 と本家の比較結果、正式回帰 ID と OS 別判定を版別履歴と SQLite で確認できます。正式回帰の測定版、表示・入力の確認版、公開版の3つを区別しています。公開版では同梱文書を更新しました。実行コード・仕様データ・試験資産が同一であることを確認し、正式回帰と表示・入力の結果を引き継ぎました。

本家 Emuera 1.824+v24 の保存観測との比較では、CPython と PyPy のそれぞれで、主シナリオ2,898件のうち Windows は全件が所定の範囲で一致し、Linux は2,888件が一致、10件が環境固有差でした。公開前のビルド（pyz `353945e4…`）で主シナリオのうち表示・入力に関わる114件を再確認し、その他は実行経路が変わっていない既存の観測を引き継ぎました。Windows の長押し4件は、隔離した Tk 画面でキー状態を再現した結果です。

製品固有の正式回帰は CPython で実施し、別に集計しました。4,423件のうち、Windows は4,413件が合格、10件が対象外、Linux は4,393件が合格、30件が対象外で、失敗・エラーは両環境とも0件でした。

3.2.0 の正式回帰 ID 全4,290件を維持し、133件を追加しました。3つのビルドそれぞれでソースと試験資産を復元し、対応する source ZIP の全4,210ファイルと一致することを確認しました。

[版別登録記録](compatibility/release-history.html)・[正式回帰の証拠ZIP](evidence/version-comparison-3.5.0/2e3f3d6af714835d45b919089637f5d019e8588c9d2cae9bb58b03f6d81ae572/receipts.zip)

構文114件と補助83モードは別母集団です。TWAITZERO01の条件と本家対照は[専用記録](evidence/twaitzero01-350/README.ja.md)を参照してください。

## 1.2.0

- 主シナリオ2,898件すべてで、所定の有限範囲の観測を完了しました。保存した端末出力の再比較では2,544件が一致し、354件はその経路では未確認です。GUIや停止時状態など別に登録した観測があります。当初のシナリオ判定は維持しています。[結果と確認範囲](docs/ja/results.md)・[追加観測の記録](evidence/native-v24/main-review06/README.ja.md)
- 初回の再生で観測点が不足していた 684 件を、保存原票、本家の再観測、診断による停止、実 GUI などから照合しました。うち 10 件は環境固有差です。[終了確認の比較](evidence/version-comparison-3.2.0/exit-confirmation/README.ja.md)と、マウス座標 4 件の[派生 ERB と再現条件](evidence/native-v24/main-review06/pointer-replay/README.ja.md)も収録しています。
- 実測したPyEmuera 3.2.0の正式回帰記録は4,290 IDです。完全なpyz SHA-256で対象を選びます。Windowsは4,279 PASS・11 SKIP、Linuxは4,263 PASS・27 SKIPで、FAILとERRORは両OSとも0件でした。[実測ビルドの正式記録](evidence/version-comparison-3.2.0/review06-c28255cc-formal/summary.json)・[再生手順](harness/playlists/README.ja.md)
- 本家保存観測との互換性比較、本家の再観測、版間比較、保存証拠の照会、PyEmuera製品回帰の用途を整理しました。[開発者向け手順](docs/ja/developers.md)

## 1.1.0

- エンジンの版ごとに観測と比較を追加し、[版別の観測履歴](compatibility/case-history.html)から条件と証拠を確認できるようにしました。主シナリオの当初の判定は台帳に残しています。
- SQLiteデータベースの生成、回帰資産の抽出、実行・観測・比較・訂正を登録する共通形式を追加しました。
- [クイックスタート](docs/ja/quickstart.md)、[結果の読み方](docs/ja/reading.md)、[開発者向け手順](docs/ja/developers.md)を追加しました。
- 歴代208件の[Emuera配布物の目録](preservation/README.ja.md)を案内しています。調査に使用したEmuera1824+v24は配布番号493です。

## 1.0.0

互換性調査の初版を公開しました。694対象のリファレンス、2,898件の主シナリオ、保存観測、オフライン閲覧ページを収録しています。
