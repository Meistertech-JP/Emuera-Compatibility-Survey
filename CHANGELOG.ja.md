# 変更履歴

[English](CHANGELOG.md)

## 1.2.0 公開前候補

- 主シナリオ2,898件、製品正式回帰、構文114件、補助16項目・83モードを再生できます。製品正式回帰は指定した実行ファイルのSHA-256から対象IDとテスト資産を選びます。[再生手順](harness/playlists/README.ja.md)
- 構文・補助試験のERB、設定、入力と保存済みの観測をケースIDで参照できます。JSON・JSONLの正本から日英の閲覧画面とSQLiteを生成できます。[検索と再生成](docs/ja/developers.md)
- 3.1.0正式版と3.2.0のクリック入力修正候補を比較しました。主シナリオのうち222件は対象処理後の値まで未確認です。参照GUIの9条件では保存済みの本家画像・マウス入力とも照合しました。[比較範囲と原票](evidence/version-comparison-3.2.0/README.ja.md)

- 前回候補（`2747acdd…`）の初回正式回帰は4,098件（PASS / SKIP / FAIL / ERRORの順に 4085 / 8 / 2 / 3）。[最終候補のビルド別結果](evidence/version-comparison-3.2.0/final-candidate/README.ja.md)

配布候補 `5206bbd7…` は4,098正式ID・別枠22 IDです。[描画資源とGUIステータスの受入](evidence/version-comparison-3.2.0/scoped-acceptance/README.ja.md)

## 1.1.0

- エンジンの版ごとに観測と比較を追加し、[版別の観測履歴](compatibility/case-history.html)から条件と証拠を確認できるようにしました。主シナリオの当初の判定は台帳に残しています。
- SQLiteデータベースの生成、回帰資産の抽出、実行・観測・比較・訂正を登録する共通形式を追加しました。
- [クイックスタート](docs/ja/quickstart.md)、[結果の読み方](docs/ja/reading.md)、[開発者向け手順](docs/ja/developers.md)を追加しました。
- 歴代208件の[Emuera配布物の目録](preservation/README.ja.md)を案内しています。調査に使用したEmuera1824+v24は配布番号493です。

## 1.0.0

互換性調査の初版を公開しました。694対象のリファレンス、2,898件の主シナリオ、保存観測、オフライン閲覧ページを収録しています。
