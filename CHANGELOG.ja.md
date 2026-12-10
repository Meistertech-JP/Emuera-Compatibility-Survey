# 変更履歴

[English](CHANGELOG.md)

## 1.2.0 公開前候補

- 主シナリオ2,898件、製品正式回帰、構文114件、補助16項目・83モードを再生できます。製品正式回帰は指定した実行ファイルのSHA-256から対象IDとテスト資産を選びます。[再生手順](harness/playlists/README.ja.md)
- 構文・補助試験のERB、設定、入力と保存済みの観測をケースIDで参照できます。JSON・JSONLの正本から日英の閲覧画面とSQLiteを生成できます。[検索と再生成](docs/ja/developers.md)
- 3.1.0と3.2.0の最初の版間比較では、222件で対象処理後の値を確認できませんでした。review-05で元の観測を残し、到達した状態や、本家が止まる場合の診断と停止前の作用を追記しました。長押し2件には実GUIで押下中と解放後を確認した記録があります。[元の版間比較](evidence/version-comparison-3.2.0/README.ja.md)・[222件の追補](evidence/version-comparison-3.2.0/review-05-03f8e194/m3-case-review.jsonl)・[長押しの観測](evidence/review05-warm-key-real-gui/README.ja.md)

- 参照GUIの9条件で、本家に保存された画像とマウス入力を照合しました。[GUIを含む初回比較](evidence/version-comparison-3.2.0/README.ja.md)
- 本家の観測による互換性検証とPyEmueraの製品回帰を独立した再生リストに分けました。過去のビルドの結果も参照できます。[ビルド別の回帰記録](evidence/version-comparison-3.2.0/final-candidate/README.ja.md)

## 1.1.0

- エンジンの版ごとに観測と比較を追加し、[版別の観測履歴](compatibility/case-history.html)から条件と証拠を確認できるようにしました。主シナリオの当初の判定は台帳に残しています。
- SQLiteデータベースの生成、回帰資産の抽出、実行・観測・比較・訂正を登録する共通形式を追加しました。
- [クイックスタート](docs/ja/quickstart.md)、[結果の読み方](docs/ja/reading.md)、[開発者向け手順](docs/ja/developers.md)を追加しました。
- 歴代208件の[Emuera配布物の目録](preservation/README.ja.md)を案内しています。調査に使用したEmuera1824+v24は配布番号493です。

## 1.0.0

互換性調査の初版を公開しました。694対象のリファレンス、2,898件の主シナリオ、保存観測、オフライン閲覧ページを収録しています。
