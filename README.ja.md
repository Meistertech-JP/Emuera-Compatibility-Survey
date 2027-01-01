# Emuera互換性調査

[English](README.md)

この資料は、本家 Emuera 1.824+v24 で命令・関数・構文がどのように動くかを調べた記録です。ERB の書き方を調べたり、同じ入力で別のエンジンの動作を本家と比べたりできます。この ZIP を展開し、[`index.html`](index.html) を開くと、命令リファレンスや[版別履歴](compatibility/release-history.html)をオフラインで読めます。

## Survey 1.4.0 · PyEmuera 3.6.0

配布ファイル [Emuera-Compatibility-Survey-1.4.0.zip](https://github.com/Meistertech-JP/Emuera-Compatibility-Survey/releases/tag/v1.4.0) をすべて展開し、[index.html](index.html) を開くとオフラインで閲覧できます。

本家 Emuera 1.824+v24 の保存観測と照合した主シナリオは 2,898 件です。CPython・PyPy ともに Windows では全件、Alpine Linux では 2,896 件が所定範囲で一致しました。前版で Linux の環境差となった 10 件を実際の Tk で再確認し、Arial に関する 2 件が残りました。所定範囲の未確認は 0 件です。以前の観測を含む集計で、実測版で別途再確認した 31 条件は加算していません。

PyEmuera 固有の正式回帰は別集計です。4,461 件のうち Windows では 4,451 件合格・10 件対象外、Linux では 4,431 件合格・30 件対象外で、失敗とエラーはありません。公開版は実行コード、仕様、試験資産が実測版と同一のため、実測結果を引き継いでいます。

[版別履歴](compatibility/release-history.html) で本家との照合結果と製品試験を切り替えられます。[製品回帰の復元手順](harness/fixtures/regression/README.ja.md) · [PyEmuera 3.6.0](https://github.com/Meistertech-JP/PyEmuera/releases/tag/v3.6.0)

## まず読むページ

| 調べたいこと | ページ |
| --- | --- |
| 命令・関数・構文を調べる | [日英対応の命令リファレンス](docs/survey-browser.html) |
| 検索からケースの表示まで試す | [クイックスタート](docs/ja/quickstart.md) |
| 判定・観測・確認範囲を理解する | [調査結果](docs/ja/results.md)・[調査記録の読み方](docs/ja/reading.md) |
| 保存された本家観測で互換実装を検証する | [再生リスト](harness/playlists/README.ja.md) |
| PyEmuera製品の正式回帰を実行する | [正式回帰fixtureの説明](harness/fixtures/regression/README.ja.md) |
| 記録検索、SQLite生成、観測登録を行う | [開発者向け手順](docs/ja/developers.md) |
| 本家の実測値とケースの条件 | [保存観測](evidence/native-oracle-20261117/docs/native-oracle.html)・[入力と条件](cases/README.ja.md)・[照会例](tools/CASE_READER.ja.md) |

## PyEmuera 3.5.0 の登録済み結果

[PyEmuera 3.5.0](https://github.com/Meistertech-JP/PyEmuera/releases/tag/v3.5.0) の正式回帰の測定版、表示・入力の確認版、公開版の3つを区別しています。公開版では同梱文書を更新しました。実行コード・仕様データ・試験資産が同一であることを確認し、正式回帰と表示・入力の結果を引き継ぎました。

本家 Emuera 1.824+v24 の保存観測との比較では、CPython と PyPy のそれぞれで、主シナリオ2,898件のうち Windows は全件が所定の範囲で一致し、Linux は2,888件が一致、10件が環境固有差でした。公開前のビルド（pyz `353945e4…`）で主シナリオのうち表示・入力に関わる114件を再確認し、その他は実行経路が変わっていない既存の観測を引き継ぎました。Windows の長押し4件は、隔離した Tk 画面でキー状態を再現した結果です。

製品固有の正式回帰は CPython で実施し、別に集計しました。4,423件のうち、Windows は4,413件が合格、10件が対象外、Linux は4,393件が合格、30件が対象外で、失敗・エラーは両環境とも0件でした。

[版別登録記録](compatibility/release-history.html)・[正式回帰の証拠ZIP](evidence/version-comparison-3.5.0/2e3f3d6af714835d45b919089637f5d019e8588c9d2cae9bb58b03f6d81ae572/receipts.zip)

構文114件と補助83モードは別母集団です。TWAITZERO01の条件と本家対照は[専用記録](evidence/twaitzero01-350/README.ja.md)を参照してください。

## Survey 1.2.0の結果

型付き調査対象 694 件、主シナリオ 2,898 件、検証要件 3,359 件を収録しています。別枠に構文試験 114 件と補助調査 16 項目（83 実行モード）があります。

PyEmuera 3.2.0 で保存した**端末出力を本家と再比較**すると、2,544 件が一致し、354 件は端末出力だけでは判定できませんでした。実 GUI、入力、停止時の状態も調べた結果、全 2,898 件でそれぞれの確認範囲に必要な観測が揃いました。このうち 10 件は[フォントや表示幅に由来する差](docs/ja/results.md)です。

ここに記載するPyEmuera 3.2.0の正式回帰記録は、実測したpyz `72db890058df19c6b98e8571809231c1b1691dc6b86bbe04413088067ead0ea6` の4,290 IDを対象とします。Windowsは4,279 PASS・11 SKIP・FAIL 0・ERROR 0、Linuxは4,263 PASS・27 SKIP・FAIL 0・ERROR 0でした。SKIPはOSや利用可能な機能によるもので、合格数には含みません。[実測ビルドの正式回帰記録](evidence/version-comparison-3.2.0/review06-c28255cc-formal/summary.json)・[ID索引](cases/regression-inventories/index.json)・[再生手順](harness/playlists/README.ja.md)を参照してください。

初回の PyEmuera 3.0.0 との比較結果（一致 1,711 件、差異 1,071 件、未確認 99 件、実行阻害など 17 件）も当時の条件とともに残しています。

## 他の独立実装の調査結果

| 実装 | 一致 | 不一致 | 未判定 | 実行・観測不可 |
| --- | ---: | ---: | ---: | ---: |
| emuera-rs v0.2.2（Linux CLI） | 2,515件 | 416件 | 81件 | 83件 |

- UTF-16サロゲートのテストでは、本家は完走するが、emuera-rsは正規表現の評価で停止する。
- タイマー付き1文字数値入力に不正値 `x` を入れるとLinux CLIは停止する。本家とemuera-rsのWindows GUIは次の入力 `7` を受理した。

[ケース別結果と再現手順](comparisons/emuera-rs/v0.2.2/README.ja.md) · 測定時のSurveyは凍結リビジョン `70520264`。

[shihou1115/emuera-rs](https://github.com/shihou1115/emuera-rs)

当互換性調査のご利用ありがとうございます。

## 記録の使い方

命令リファレンスには各対象の有限な確認範囲があり、ケースと証拠へ移動できます。[版別の観測履歴](compatibility/case-history.html)では、ビルドごとに条件・観測・比較・根拠を分けて表示します。後続観測が当初の判定を置き換えない理由は[調査記録の読み方](docs/ja/reading.md)を参照してください。保存観測は[証拠資料の一覧](docs/ja/collections.md)、収録範囲は[来歴](docs/ja/provenance.md)にまとめています。

本家との比較は `compatibility`、本家の再観測は `native`、版間比較は `versions`、保存記録の照会は `evidence` です。PyEmuera の正式回帰には専用の `regression` リストを使います。他の実装と比較するときは、[再生手順](harness/playlists/README.ja.md)の `--adapter` で起動方法と出力の読み方を指定します。

`python -B tools/query.py SET` は対象名またはケースIDを完全一致で検索し、UTF-8のJSONを出力します。終了コード0は検索の完了を示し、ケースの合格を意味しません。SQLite生成、証拠照会、登録方法は[開発者向け手順](docs/ja/developers.md)を参照してください。

比較した実行体は[環境記録](manifests/environment.json)、有限な比較とGUI条件は[調査方法](docs/ja/method.md)に記載しています。ハーネスは選定した式と保存済み実行を扱うもので、過去の実行すべてを再現するものではありません。

## ライセンスと履歴

本リポジトリで作成した検証資料と編集部分には[MITライセンス](LICENSE)を適用します。第三者素材と条件は[構成物の権利表示](LICENSES/README.ja.md)、同梱するEmuera 1.824 +v24のアーカイブは[配布案内](vendor/emuera/README.ja.md)を参照してください。

リリース履歴は[変更履歴](CHANGELOG.ja.md)にあります。
