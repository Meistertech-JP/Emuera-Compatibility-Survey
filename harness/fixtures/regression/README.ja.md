# PyEmuera正式回帰

## Survey 1.4.0 · PyEmuera 3.6.0

正式回帰 4,461 件を実測した review-03 と、文書更新後の公開版のハッシュを分けて記録しています。[登録記録](../../../cases/regression-inventories/3.6.0-publication.json) に、配布コミットとソースの変更一覧もあります。review-01（4,449 件）、review-02（4,457 件）、review-03 の観測原票はそのまま参照できます。

- 実測版 pyz SHA-256 `8b5a60f764d2f1477ca81da5d490c1c20c517621a8964beace4276b5ffff7eb5`
- 公開版 pyz SHA-256 `deb658bf15ba45a7dbfa3cabfda975f8448c986207cee959fc4c0c31c355aee9`
- 公開版 runtime ZIP SHA-256 `b9ee7c7460a22e41a88e20d5dd2fb72ea56e2ec3075b2112d98b9c8c430a5939`

公開版の PyEmuera.pyz と source ZIP を、展開した Survey フォルダーと同じ親フォルダーに置きます。Survey のルートから実行してください。検査用に新しい出力先を指定します。

```console
python -B tools/release_history.py verify --require-release --check-html
python -B tools/replay_survey.py regression --engine ../PyEmuera.pyz --source-sha256 e6b918dbb89e08858dd7465b626a06f2e526aa059b7532bd8aba3b3db8c9d91c --source-zip ../PyEmuera-3.6.0-source.zip --restore-only --output ../restore-360
```

復元に必要なのは Survey と対応する pyz です。source ZIP がない場合は `--source-zip` とその引数を省略できます。指定した場合は全 4,224 ファイルの内容を照合します。

## PyEmuera 3.5.0 の登録済み正式回帰

製品固有の正式回帰は CPython で実施し、別に集計しました。4,423件のうち、Windows は4,413件が合格、10件が対象外、Linux は4,393件が合格、30件が対象外で、失敗・エラーは両環境とも0件でした。 3.2.0 の正式回帰 ID 全4,290件を維持し、133件を追加しました。3つのビルドそれぞれでソースと試験資産を復元し、対応する source ZIP の全4,210ファイルと一致することを確認しました。 [版別登録記録](../../../compatibility/release-history.html)・[正式回帰の証拠ZIP](../../../evidence/version-comparison-3.5.0/2e3f3d6af714835d45b919089637f5d019e8588c9d2cae9bb58b03f6d81ae572/receipts.zip)

[English](README.md) · [再生リスト](../../playlists/README.ja.md)

### 3.5.0 公開版の復元と照合

配布用の `PyEmuera.pyz`（SHA-256 `2dbae3bc07c568dc31d287807c3500aaffe39515c5df5e92e5aea44a518af11c`）と Release 添付の `PyEmuera-3.5.0-source.zip` を Survey フォルダーの隣に置き、Survey のルートで実行します。復元だけを行う場合は `--source-zip` とその引数を省略できます。出力先は新しいフォルダーを指定します。

```console
python -B tools/release_history.py verify --check-html
python -B tools/replay_survey.py regression --engine ../PyEmuera.pyz --source-sha256 53ea4cafeaaddbb6aade4d2fe7af6af8c2bd284b2217e054bb78b2b15b70090a --source-zip ../PyEmuera-3.5.0-source.zip --restore-only --output ../restore-350
```

| 用途 | pyz SHA-256 |
| --- | --- |
| 正式回帰の実測 | `e0a5f2a3e62880334901c2ff3f51b90ad8a015161993a309bf3dda7513868bf6` |
| 表示・入力114件の再確認 | `353945e49de8f8739bc2f00b8bfa9438250f4e2d55498f78353520b104b566d2` |
| 文書更新後の公開版 | `2dbae3bc07c568dc31d287807c3500aaffe39515c5df5e92e5aea44a518af11c` |

公開版では同梱文書を更新しました。実行コード・仕様データ・試験資産が同一であることを確認し、正式回帰と表示・入力の結果を引き継ぎました。

他の2版も、該当する pyz があれば復元できます。上の例でエンジンを差し替え、`--source-sha256` と `--source-zip` の両方を値ごと省き、別の出力先を選んでください。

## 3.2.0 の記録と従来の手順

正式回帰はPyEmuera固有の製品動作を検証します。対象IDはPyEmueraのzipappの完全なSHA-256で選びます。同じ版番号のビルドが複数あるため、版番号だけでは実行体を特定できません。実測した3.2.0のpyzは `72db890058df19c6b98e8571809231c1b1691dc6b86bbe04413088067ead0ea6` で、4,290 IDです。[ID索引](../../../cases/regression-inventories/index.json)を参照してください。

配布版の pyz は `091f916d89ed7ba1d401739bf7c0fee962a1a17103fcac8c8f9c2f42a24018f0`、対応する source ZIP は `f2a688f6759d31860503341410b20798c2e2a62df2cfa52d3e7a6f31ec13a276` です。配布文書の更新に伴いハッシュが変わりました。正式回帰の 4,290 ID、実行コード、仕様データ、試験入力は実測版と同一です。配布版のファイルだけを復元するには、次のコマンドの末尾に `--restore-only` を付けます。

Surveyのルートで、Python 3.11以降、登録済みzipapp、新しい出力先を指定して実行します。

```console
python -B tools/replay_survey.py regression --engine ../engines/PyEmuera.pyz --output ../formal-run
```

エンジンを起動せずに保存済み正式結果を照会するには、`python -B tools/replay_survey.py regression --mode evidence` を実行します。IDを絞る場合は `--case TEST_ID` を追加します。[実測ビルドの正式記録](../../../evidence/version-comparison-3.2.0/review06-c28255cc-formal/summary.json)では、Windowsが4,279 PASS・11 SKIP、Linuxが4,263 PASS・27 SKIPで、両OSともFAIL・ERRORは0件です。SKIPはその環境の機能上、試験が実行されなかったことを示し、合格には含みません。理由は記録内でIDごとに確認できます。

ランナーは登録済みのソースとfixtureを出力先へ復元してバイト列を検証し、対応する製品テストランナーをrelease suiteで実行します。`cases.jsonl` は正式IDごとの結果、`summary.json` はビルド・件数・SKIP理由、`official.json` と `official.log` は製品ランナーの原出力です。TkやローカルHTTP fixtureを使う試験があります。別の登録済みzipappを `--baseline` で指定すると新たな比較ができます。既存の出力先は再利用しないでください。

過去のリリースと開発ビルドも、それぞれのID・fixtureとともに索引に残しています。報告を比較するときは、必ずpyzの完全なSHA-256を照合し、必要に応じて登録済みソースZIPのSHA-256も確認してください。他の再生リストとモードは[再生手順](../../playlists/README.ja.md)を参照してください。

fixtureには元の製品の権利表示とライセンスを保全しています。

## 復元に使うファイルと登録方法

[共通レイアウト](layout.json)、[共有データ](objects.zip)、[回帰用の入力](../../../cases/regression-baseline.zip)、指定した pyz、ビルド別の差分からソースを復元します。以前の版の[権利表示](notices/3.1.0/)も保存しています。実際に復元した版の LICENSE と THIRD_PARTY_NOTICES.md を確認してください。

同じバージョン番号のビルドを登録する場合は、次のようにハッシュを指定します。同じ pyz でソースだけが変わる場合は `--supersedes` に旧ソースの SHA-256 を指定します。旧版は `previous_sources` に残り、再生時に `--source-sha256` で選択できます。

```console
python -B harness/fixtures/regression/add_candidate.py ../engines/PyEmuera-3.2.0-source.zip --source-sha256 SOURCE_SHA256 --pyz-sha256 PYZ_SHA256
```
