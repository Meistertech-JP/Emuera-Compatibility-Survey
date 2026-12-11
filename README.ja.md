# Emuera互換性調査

[English](README.md)

Emueraは、ERBとCSVで書かれたバリアントを実行します。このリポジトリは、本家Emuera 1.824 +v24で選んだ命令・関数・構文がどう動いたかを記録し、比較を行った箇所ではPyEmueraの結果も残しています。ERBを書く人、互換エンジンを実装する人が参照する技術資料です。バリアントそのものは配布しません。

初回の台帳には、型付き対象694件、主シナリオ2,898件、検証要件3,359件、別枠の構文114ケース、補助16項目があります。その後の記録は、当初のシナリオ判定を残したまま、版ごとの実行、保存観測、比較を追加しています。1回の実行が複数ケースの記録になることがあるため、行数はプロセスの起動回数ではありません。

1.2.0は公開前候補です。製品正式回帰の対象IDは、pyzと対応するソースZIPのSHA-256で特定できます。直近の正式回帰の記録には、Windows・Linuxそれぞれの結果とスキップ理由があります。[変更履歴](CHANGELOG.ja.md)・[ビルド別の正式ID索引](cases/regression-inventories/index.json)・[直近の正式回帰記録の所在とSHA-256](evidence/version-comparison-3.2.0/review06-latest-formal.json)

3.2.0 review-05の本家基準の再生結果には、Windows・Linuxで実行した主シナリオ、構文、補助試験を収録しています。固定222件の追補では、停止前の作用や実GUIも確認しました。先行判定で限定・未確認だった2件は、実GUIで押下中と解放後のキー状態を照合しました。[本家基準の再生結果](evidence/native-v24/playlist-replays-review05/README.ja.md)・[固定222件の先行判定](evidence/version-comparison-3.2.0/review-05-03f8e194/m3-case-review.jsonl)・[2件の実GUI追試](evidence/review05-warm-key-real-gui/README.ja.md)

review-06では、主シナリオのうち端末再生で未確認だった684件について、保存済みの本家原票、追加観測、実GUIの結果を照合しています。ケースごとに、初回の判定、再比較、別経路の根拠と残る未確認項目を参照できます。[追加照合の読み方](evidence/native-v24/main-review06/README.ja.md)

互換性の判定基準はEmuera 1.824+v24の保存観測です。GUIでは本家でも観測できる入力や描画を検証します。同じ操作で測った描画性能は、実行環境と測定条件を添えて記録できます。翻訳設定ファイルの読み込みやJSONLの通信仕様など、PyEmuera固有の機能は独立した製品正式回帰で扱います。

[終了確認の本家比較](evidence/version-comparison-3.2.0/exit-confirmation/README.ja.md)

## 最初に開く場所

| 調べたいこと | 開くページ |
| --- | --- |
| 命令・関数・構文の仕様 | [命令リファレンス](docs/survey-browser.html) |
| 本家Emueraの実行結果と根拠 | [保存した実行結果](evidence/native-oracle-20261117/docs/native-oracle.html)と[証拠資料の一覧](docs/ja/collections.md) |
| バージョンごとの違い | [版別の観測履歴](compatibility/case-history.html) |
| 互換実装を本家Emuera 1.824+v24の保存観測で検証する | [互換性の再生手順](harness/playlists/README.ja.md) |
| PyEmuera 3.1.0と3.2.0候補の版間比較 | [全ケースの比較・観測範囲](evidence/version-comparison-3.2.0/README.ja.md) |
| 特定ケースの検証条件 | [ケースデータ](cases/README.ja.md)と[ケース表示](tools/CASE_READER.ja.md) |
| 4種類の試験をそれぞれ全件再生する | [再生リストと実行手順](harness/playlists/README.ja.md) |
| 自分で比較・再実行する | [ハーネス](harness/README.ja.md) |
| 記録を検索する、回帰資産を取り出す | [開発者向け手順](docs/ja/developers.md) |
| 新しい観測を登録する | [登録手順](docs/ja/developers.md#観測を登録する) |
| 過去の調査資料をたどる | [証拠資料の一覧](docs/ja/collections.md)と[歴代配布物の保全](preservation/README.ja.md) |

配布物を展開し、[`index.html`](index.html) をブラウザで開きます。ローカルサーバーなしで、リファレンス、版別履歴、用語集、選定した証拠へ進めます。[クイックスタート](docs/ja/quickstart.md)では、`PRINTW` の検索、日英の切り替え、ケースの選択、版ごとの比較、証拠ファイルの開き方を順に説明します。

[調査結果の読み方](docs/ja/reading.md)では、対象、要件、ケース、実行、観測、比較、証拠の区別と、当初の判定と後続観測の読み分けを説明します。公開資料で確認できる範囲と、別に保全している原票の扱いは[来歴](docs/ja/provenance.md)にまとめています。

## 収録しているもの

[命令リファレンス](docs/survey-browser.html)では、694対象の機能、構文、使用例、期待される効果を日英で読めます。保存した画面は、比較を読みながら画面内に固定できます。[版別の観測履歴](compatibility/case-history.html)では、本家Emuera、公開版PyEmuera 3.0.0、識別できた開発ビルドの条件と観測をケースごとに表示します。

当初のシナリオ台帳は、局所一致1,711件、局所差異1,071件、未検証99件、中断・証拠不備等17件です。対象単位の判定は別の集計です。両方の内訳と、それぞれの確認範囲は[調査データの読み方](docs/ja/results.md)にあります。

`python -B tools/query.py SET` は、対象名またはケースIDを完全一致で検索し、UTF-8のJSONを出力します。コマンドは返した記録を検査します。終了コード0は検索が完了したという意味で、そのケースが合格したという意味ではありません。出力例と、SQLite・回帰抽出・登録のコマンドは[開発者向け手順](docs/ja/developers.md)にあります。

## 範囲

この調査はPyEmuera本体とは別の資料です。比較した実行体は[環境記録](manifests/environment.json)で識別します。有限の比較範囲と、Windows上のGUIを使う条件は[調査方法](docs/ja/method.md)にあります。[ハーネス](harness/README.ja.md)が扱うのは、選定した式の比較と保存済みの再実行です。過去の実行をすべて再現する仕組みではありません。

このリポジトリで作成した検証資料と編集部分には[MITライセンス](LICENSE)を適用します。第三者の素材と再利用条件は[構成物の権利表示](LICENSES/README.ja.md)を参照してください。同梱しているEmuera 1.824 +v24のアーカイブには、[配布案内](vendor/emuera/README.ja.md)を付けています。

## リリース1.1.0

公開済みの[1.0.0](https://github.com/Meistertech-JP/Emuera-Compatibility-Survey/releases/tag/v1.0.0)から、次の点が変わりました。

- [版別の観測履歴](compatibility/case-history.html)で、エンジンの版ごとに観測結果、比較、証拠を確認できます。主シナリオの当初の判定は台帳に残しています。
- SQLiteデータベースの生成、回帰資産の抽出、実行・観測・比較・訂正を登録する共通形式を追加しました。
- [クイックスタート](docs/ja/quickstart.md)、[結果の読み方](docs/ja/reading.md)、[開発者向け手順](docs/ja/developers.md)を追加しました。
- 歴代208件の[Emuera配布物の目録](preservation/README.ja.md)を案内しています。調査に使用したEmuera1824+v24は配布番号493です。

過去のリリースについては[変更履歴](CHANGELOG.ja.md)を参照してください。
