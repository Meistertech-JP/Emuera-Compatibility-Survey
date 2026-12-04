# 製品正式release suiteの全件実測

2026年12月3日、サーベイの再生CLIを使い、2版の正式release suiteをWindowsの版別非表示デスクトップで全件実行した。各版で照合した配布ソースに同梱の正式ランナー、テスト原票と対象pyzを使用した。

| 対象 | 正式release ID数 | 実測receipt |
|---|---:|---|
| PyEmuera 3.1.0 | 3,925 | [3.1.0.json](3.1.0.json) |
| PyEmuera 3.2.0 比較候補 | 4,071 | [3.2.0.json](3.2.0.json) |

スキーマは `pyemuera.formal-release-receipt.v1`。各receiptの `results[test_id].outcome` がそのIDの最終判定で、SKIPには正式試験の `reason` を収録した。`observed_skip_conditions` に観測環境での条件を記した。集計は正式IDを単位とし、subtestや発見対象のcharacterization専用22 IDを件数に足していない。

エンジン・正式ソース・ランナー・再生CLI・ID原票はSHA-256で識別できる。`test_inventory` と `playlist` はサーベイルートからの相対パス。`environment` はホストOS、PythonとGUIの実行条件を示す。実行は2版並列で、所要時間は受入の経過記録である。

[再生手順](../../../../../harness/fixtures/regression/README.ja.md)・[正式ID索引](../../../../../cases/regression-inventories/index.json)・[この全件記録のSHA-256](SHA256SUMS)

上位のformalディレクトリにある312件の選定試験と直列追試は、サーベイの原ケースとの対応を調べた先行実行の原記録である。そちらにある初回FAILと再試験結果は、今回の全件実測とは独立して参照できる。
