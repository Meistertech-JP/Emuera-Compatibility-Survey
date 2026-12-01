# 優先182件のポータブル証拠レビュー

[公開索引](index.json)は固定182件の各ケースを、調査台帳の元判定、486件復旧コレクションの投影、保存観測、公開ファイルへ結び付けます。[scope一覧](priority-182-scope.json)には再照合範囲、側別出力の対応、ハッシュを収録しています。HTML版は[オフライン索引](index.html)から閲覧できます。

## 判定と参照の読み方

`case_map.scenario_verdict` は `results/survey.json` と公開ケースMAPに記録された元の有限範囲判定です。再照合ステータスの `audited` は別途記録された意味的レビューを指します。各ケースの `original_output_matches` は保存出力とSHA-256が一致する公開ファイルを示します。そのうち、復旧記録でケース・エンジン・出力グループとの対応が確認できるファイルは `archive_attributed_file_ids` に記録しています。HTMLの「SHA一致の別パス」では、内容が同一の参照を確認できます。実行との対応を確認するには、ケース別の比較票やアーカイブ記録を参照してください。

従来のoriginal-output復旧コレクションは189件で、167件がエンジン実行のログ・stdout・stderr、22件が `COMPARISON.json` または `OBSERVATIONS.json` です。後者は値や判定理由を含む補助記録として `supporting_readback_files` にケース別リンクし、片側の実行出力としては数えていません。この索引で原バイトを検証できる出力は両側145件、片側6件、該当なし31件です。714ファイルに対する関連付けは5,755件です。5ケースの診断ログ11ファイルは絶対パスを伏せて `path_redacted_outputs` に収録し、補助JSON 2ファイルもローカルパスを伏せています。いずれも原本と公開版のSHA-256を別々に記載しています。両エンジンに共通する出力ファイル対応は2件です。

イベント宣言の10ケースには、別枠で100件のreadback記録を収録しています。各ケースのERB入力・設定と、Emueraの2回のログ、PyEmueraのstdout・stderrをエンジン側と実行回からたどれます。HTML索引の「イベント宣言の側別記録」列とJSONの `event_declaration_records` が参照先です。この100件は上記714個の原バイト一致集計とは別の証拠集合です。

関数宣言の停止5ケースでは、ケースMAPに収録済みのPyEmuera側stdout・stderr全10ファイルへ、HTML索引のPyEmuera出力欄またはJSONの `function_declaration_streams` から移動できます。各リンクはケース、ストリーム、SHA-256に対応します。原バイト一致145/6/31と714ファイルは従来のスコープ一覧に基づく集計です。

配列集計の20 IDを固定182件の実ID集合に照合した結果、20件すべてがすでに登録済みで、歴史的な両側出力146件にも含まれていました。新しい証拠はケースの追加ではなく、同じ20ケースの入力と識別可能な実行読戻しです。各ケースの `recovered_array_readback` は入力fixture、Nativeログ、PyEmuera stdout・stderrをリンクし、`array_recovery_provenance.json` は読取専用アーカイブのSHA-256、ケース別の正確な7zメンバー名とハッシュ、同梱80ファイルを記録します。入力はNative/PyEmuera双方の実行前後で同じSHAでした。PyEmueraの診断は `E_ARGUMENT` が8件、逆順範囲の `E_INDEX` が12件です。Nativeログには `VALUE=0` が4件、`VALUE=2` が8件、`VALUE=8` が8件あります。

この追補は `current_public_availability.recovered_array_readback` と各ケースの `recovered_array_readback` から辿れます。現在の原バイト一致145/6/31、5,755関連付け、714ファイルの値にはこの追加ログを加算していません。これは保存実行の復旧で、再実行ではありません。

保存観測へのポインターは115件、非空の出力抜粋は75件、ケースMAPのreviewed-file参照は25件・86参照です。これらを合わせると182件すべてに少なくとも一つの公開証拠経路があります。公開可用性の経路と、両側の実出力が揃うことは別の集計です。

## 限界

この束は全182件の意味的再照合レポート本文を含みません。再照合の範囲と `audited` 状態、元の判定、ハッシュ検証可能な実出力・補助記録を提供しますが、182件すべてについて判定理由の文章を復元できるとは限りません。理由や具体値はケース別の同梱出力・補助記録に明記されている範囲で確認してください。記載がない理由は不明として扱います。

486件復旧コレクションの行は台帳投影で、元の証拠素材そのものではありません。索引から開くリンクは相対パスで、非公開レポートへのリンクは含みません。回収JSONや実行ログは原形を保つため、当時の作業パス文字列を含む場合があります。それらは証拠本文中の記録で、束内ファイルを開くための参照先ではありません。出力ファイルの一致や保存抜粋は、過去のケースを新たに実行した結果でも、エンジン間の完全互換性の証明でもありません。各ケースの入力fixtureや環境が同一でない比較もあり得るため、判定範囲と同梱記録の制限を併せて読んでください。

## 再生成と検証

以下はリポジトリルートから実行します。

```powershell
python -B evidence/priority-182-readback-20261120/build_index.py
python -I -B evidence/priority-182-readback-20261120/verify.py
python -B -m unittest discover -s tests -p "test_priority_182_public_index.py" -v
python -I -B tools/file_set_manifest.py verify `
  --manifest evidence/priority-182-readback-20261120/manifest.json `
  --root bundle=evidence/priority-182-readback-20261120
python -I -B tools/file_set_manifest.py verify `
  --manifest manifests/public-file-set.json --root repo=.
```


## 関数宣言5ケースをCLIで再実行

WindowsとPython 3.12.10で、`FUNCTION`・`FUNCTIONS` の5ケースを同梱の元入力から再実行します。公開3.0.0では保存された標準出力・標準エラー・終了コードを照合します。開発候補886f・1c0cでは、型違いの戻り値・宣言の競合と、関数内でのOUTPUTLOGの停止について本家ログと比較します。

単一ケースには `--case FUNCTION_METHOD_UNSAFE_OUTPUTLOG` を追加できます。

~~~text
python -I -B evidence/priority-182-readback-20261120/replay_function_declaration.py SURVEY.zip PYEMUERA.pyz NEW-RECEIPT.zip --survey-sha256 SURVEY_SHA256
~~~