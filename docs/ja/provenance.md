# 来歴と、確認できる範囲

[English](../en/provenance.md) · [概要](../../README.ja.md) · [旧形式の証拠参照](results.md#旧形式の証拠参照)

この配布物には、調査記録、オフラインの閲覧画面、ケース台帳からリンクしている証拠ファイルが入っています。記録中のSHA-256は、保存されたバイト列を識別します。誰がそのファイルを作ったか、別のファイルと同じ意味を持つかは、ハッシュだけでは決まりません。

## この配布物で確認できる記録

| 資料 | 場所 | 検査で確認できること |
| --- | --- | --- |
| シナリオ台帳 | `cases/cases.jsonl`、`results/survey.json` | 主ケース2,898件のID、型付き対象、当初の判定。`verify_public_c2.py` が、記録されたダイジェストと照合します。 |
| 要件と対象 | `cases/requirements.jsonl`、`cases/targets.jsonl` | ブラウザとSQLite生成が使う検証要件3,359件、主対象694件。 |
| 公開証拠ファイル | `cases/artifacts.jsonl` と `evidence/` | 同梱ファイルのパス、バイト数、SHA-256。`query.py --case-evidence` は、表示するファイルを検査します。 |
| 版別索引 | `compatibility/runs.jsonl`、`compatibility/engines.json` | 識別できたビルドに結び付いた4,082行。`version_observations.py validate` が行の識別子と記録されたダイジェストを検査します。 |
| 旧形式の参照 | [`evidence/legacy226-source-locator-20261118/locator.json`](../../evidence/legacy226-source-locator-20261118/locator.json) | 226対象、2,476参照。この配布物で確認できる範囲によって分類されています。このツリーの保存証拠検査では、`PUBLIC_INCLUDED` が1,750件、`PUBLIC_DERIVED` が726件でした。 |
| 復元した歴史的資料 | [`evidence/legacy226-restored/`](../../evidence/legacy226-restored/index.html) | 追加選定した比較票、ログ、fixture 978件をHTMLで公開しています。 |
| ケース比較 | `evidence/case-condition-comparisons/` | 公開C2検査は、このツリーで比較記録1,158件、個別ファイル9,031件と報告しました。 |
| 本家の基準アーカイブ | [`vendor/emuera/`](../../vendor/emuera/README.ja.md) | 固定したEmuera1824+v24のアーカイブと、それに添えた権利表示。 |

`PUBLIC_INCLUDED` は、記録された原本と一致するバイト列が、相対パスまたはアーカイブ内の名前付きメンバーとして入っていることを示します。`PUBLIC_DERIVED` は、抜粋または投影が入っていて、パス、ケースID、JSON Pointerから元の観測へ戻れることを示します。`PRIVATE_RETAINED` と `MISSING_OR_UNVERIFIED` を含む残りの区分は、[旧形式の証拠参照](results.md#旧形式の証拠参照)で定義しています。

## この配布物の外で保全している原本

公開されている投影を作るために使った原票の一部は、調査リポジトリには入っていません。

- 公開用のC2検査は、元の承認とC2受入監査の全体が別に保全されていると報告します。`cases/c2-boundaries.jsonl` に含まれるv24境界3件は、適用範囲の決定です。観測されていないコマンド本体や、その後の効果は、未観測のまま残します。公開される報告には、内部の受入メモは含まれません。
- `cases/regression-baseline.zip` が参照する製品側の回帰fixtureは、そのベースラインが識別するPyEmueraの製品ツリーに属します。このリポジトリが持っているのは、引用に使うケースID、要件との対応、証拠のダイジェストです。製品のテスト一式は入っていません。
- `PRIVATE_RETAINED` の参照項目は、非公開の保管に残している原本を識別します。保管場所と原本のバイト列は公開しません。
- ハーネスを実際に動かすと、エンジンの出力や例外文にローカルのパスが含まれることがあります。[ハーネスの案内](../../harness/README.ja.md)では、新しい試行ディレクトリを手元の記録として扱います。取り込むバイトを公開する場合は、それらのパスを除くか、保存済みのダイジェストを引用してください。

過去の調査では、エンジンの観測とAIを用いた照合を併用しました。保存ファイルのハッシュは、その照合を独立した測定に変えるものではありません。比較の有限な範囲は[調査方法](method.md)にあります。

## 歴代のEmuera配布物

歴代Emueraの配布アーカイブ208件は、調査の証拠とは別に目録化しています。公開目録は [`preservation/catalog.json`](../../preservation/catalog.json)、日英の案内は [`preservation/`](../../preservation/README.ja.md) です。アーカイブ本体は、案内に記載している保全用Releaseパッケージ `Emuera-preservation-archives-20261119.zip` で配布されています。調査の基準であるEmuera1824+v24は、目録のアップロード番号493です。
