# 3.2.0 review-05の両OS再生記録

[English](README.md) · [集計と実行条件](summary.json) · [日英ケース閲覧](../../../docs/survey-browser.html)

PyEmueraのpyz `0259df50…` をWindows 10とAlpine Linuxで実行しました。主シナリオ・構文・補助モードは、同じ条件に対応するEmuera 1.824+v24の保存観測を基準に比較しました。

| 再生リスト | 件数 | 各OSの本家比較 |
| --- | ---: | --- |
| [主シナリオ](main.jsonl) | 2,898 | 観測範囲で一致347、未確認2,551 |
| [構文](syntax.jsonl) | 114 | 観測範囲で一致4、未確認110 |
| [補助モード](supplemental.jsonl) | 83 | 未確認83 |

未確認には、本家原票と入力条件の対応、比較に必要な診断や実行後の状態、GUI操作の観測が不足している場合が含まれます。各リストの `conditions` で、実際に比べた観測点と不足を確認できます。OS間の比較も同じ観測点に限定しています。

固定222件の追補では、元条件の対象後まで135件、意図した停止と直前作用まで32件、修正後の条件で47件、派生条件で6件を照合しました。残る2件は、保存済みの本家観測とLinux実Tkの安定値を照合済みで、Windows実Tkでの押下中の観測が未確認です。元の判定と追補は各ケースで参照できます。[222件の個別記録](m3-case-review.jsonl)

[製品正式回帰](regression.jsonl)は別の再生リストです。Windowsは4,176 PASS・11 SKIP、Linuxは4,162 PASS・25 SKIP、両OSともFAIL・ERRORは0件でした。両OSでSKIPした1 IDは[Windowsの本家再観測付き試験](regression-native-opt-in.json)で実行しました。[先行候補の結果](../review-05-current/README.ja.md)
