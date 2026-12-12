# 変更履歴

[English](CHANGELOG.md)

## PyEmuera 3.5.0 の登録済み比較・正式回帰

PyEmuera 3.5.0 の記録を追加しました。版別履歴と SQLite から、本家との比較結果、正式回帰の ID と OS 別判定、測定版と配布版の対応をたどれます。両ビルドのソースと試験資産をそれぞれの pyz と差分 ZIP から復元できます。

本家 Emuera 1.824+v24 の保存観測との比較では、CPython と PyPy のそれぞれで、主シナリオ2,898件のうち Windows は全件が所定の範囲で一致し、Linux は2,888件が一致、10件が環境固有差でした。配布版では主シナリオのうち表示・入力に関わる114件を再確認し、その他は実行経路が変わっていない既存の観測を引き継ぎました。Windows の長押し4件は、隔離した Tk 画面でキー状態を再現した結果です。

製品固有の正式回帰は別集計です。4,423件のうち、Windows は4,413件が合格、10件が対象外、Linux は4,393件が合格、30件が対象外で、失敗・エラーは両環境とも0件でした。

3.2.0 の正式回帰 ID 全4,290件を維持し、133件を追加しました。 登録済み資産の復元照合は、測定側 4,210件、配布側 4,210件で全件一致しました。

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
