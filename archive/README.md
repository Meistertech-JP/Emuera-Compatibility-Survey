# Historical sources / 過去資料

The accepted survey ZIP is identified by SHA-256 `433e00406f8120ab31601310f841d7d9377d7800a2313d1239b91f560c5b7a3f`. The [original survey register](../results/survey.json), [case-to-evidence map](../results/SURVEY_CASE_EVIDENCE_MAP.json) and [original evidence](../evidence/) retain their paths for citations and downstream regression fixtures. The [case catalog](../cases/README.md) joins these records for readers.

移行元は上記SHA-256の調査ZIPです。調査当時の台帳・比較票・原証拠の所在を維持しています。新しい入口は[ケース正本](../cases/README.ja.md)です。

## Priority 182 index / 優先182件の索引

In the baseline ZIP, regenerating the priority-182 index reproduces its case data but changes three provenance fields. The stored index cites earlier hashes of two source registers. Its original verifier reports `priority 182 index is missing or stale`; this also occurs in a clean extraction of the baseline. The current index now uses the baseline file hashes. Its eight index tests pass.

移行元のZIPを単独で展開しても、優先182件の索引の再生成検査は失敗します。JSONで異なるのは下表の参照SHAの3欄です。この3欄を実値に更新し、8件の索引検査に合格しました。182件の内容と判定は移行元と一致します。

| Source / 参照元 | Stored / 索引の記録 | Baseline file / 基準ZIP内の実値 |
| --- | --- | --- |
| results/SURVEY_CASE_EVIDENCE_MAP.json (two fields / 2欄) | `4675474e26288f64a50dd72f2af1ebeed688d68e860e24e60ab660216032ea24` | `ae3de8f77012eeea61efe4628cbde055207fc1356540044254cc84e7996a33b8` |
| results/SURVEY_EVIDENCE_STATUS.json | `ffc408719ca31f604509d8b99cf6e16cf034087f706055967be342bf12847ccb` | `b2679d2067ce6b27f6170bd9a668d2856ad8bd3408f1d7f67e4d25324e7cc400` |

The refreshed directory manifest also covers the existing function-declaration replay script. It verifies all 394 files.

配下の照合一覧に未登録だった既存の `replay_function_declaration.py` を追加し、394ファイルのサイズとSHA-256を照合しました。
