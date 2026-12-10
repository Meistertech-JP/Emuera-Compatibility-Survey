# 3.2.0 review-05の両OS再生記録

[English](README.md) · [集計と実行条件](summary.json) · [日英ケース閲覧](../../../docs/survey-browser.html)

PyEmueraのpyz `0259df50…` をWindows 10とAlpine Linuxで実行しました。主シナリオ・構文・補助モードは、同じ条件に対応するEmuera 1.824+v24の保存観測を基準に比較しました。

| 再生リスト | 件数 | 各OSの本家比較 |
| --- | ---: | --- |
| [主シナリオ](main.jsonl) | 2,898 | 観測範囲で一致347、未確認2,551 |
| [構文](syntax.jsonl) | 114 | 観測範囲で一致4、未確認110 |
| [補助モード](supplemental.jsonl) | 83 | 未確認83 |

未確認には、本家原票と入力条件の対応、比較に必要な診断や実行後の状態、GUI操作の観測が不足している場合が含まれます。各リストの `conditions` で、実際に比べた観測点と不足を確認できます。OS間の比較も同じ観測点に限定しています。

固定222件の追補では、元条件の対象後まで135件、意図した停止と直前作用まで32件、修正後の条件で47件、派生条件で6件を照合しました。これは上表の2,898件の再生判定とは別の個別記録です。[222件の個別記録](m3-case-review.jsonl) は変更せず、補遺原票への機械可読リンクを [追加補遺JSON](m3-case-review-evidence.json) に収録しました。読込層は各原票のSHA-256とJSON Pointerを検証し、M3判定とプラットフォーム判定をそのまま保ちます。補遺には英日両方の `condition_delta` を置き、表示対象refには `display_value: true` とJSON Pointerを明示します。読込結果の各runの `observed` は指定された値だけを原票から解決して含みます。

演算子5件と時計P37には、以前の実行記録（実行済みエンジンSHA `8604852a…`）に加え、最終b786d4ddの4環境記録を結び付けています。4環境すべてのpyz SHA-256は `ddd26405d09404313fde42609b26e1d9477763cd5b41e73a6a7be99aa7cd93ea` です。演算子は観測式を直して未呼出本体を明示的に呼ぶ派生ERB、P37はGETTIME後にOUTPUTLOGを加えた派生ERBを使います。元条件の記録・判定は置き換えていません。[4環境のJSON・raw出力](../../../evidence/review05-reached-operators-and-classic/final-b786d4dd/README.md)

キー2件には、旧エンジンの実GUI記録を保持したまま、最終b786d4ddの4実行（Windows held240/held285、Linux CPython/PyPy）を追補しました。各runは最終製品SHA `ddd26405d09404313fde42609b26e1d9477763cd5b41e73a6a7be99aa7cd93ea`、ホストJSON、対応するrawログ、比較JSONへリンクし、選定値・サンプル数・設定/実測時間を `observed` に表示します。元のERB・設定SHAは同一です。押下サンプル数は実測時間により異なり、物理的なキー押下時間は測定していません。M3判定と2,898件側の判定は維持しています。[最終4実行の比較原票](../../../evidence/review05-warm-key-real-gui/final-b786d4dd/comparison.json)・[既存の旧エンジン実GUI記録](../../../evidence/review05-warm-key-real-gui/README.ja.md)

[製品正式回帰](regression.jsonl)は別の再生リストです。Windowsは4,176 PASS・11 SKIP、Linuxは4,162 PASS・25 SKIP、両OSともFAIL・ERRORは0件でした。両OSでSKIPした1 IDは[Windowsの本家再観測付き試験](regression-native-opt-in.json)で実行しました。[先行候補の結果](../review-05-current/README.ja.md)
