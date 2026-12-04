# 補助モードの入力と観測 / Supplemental mode fixtures

[16項目 / Items](../../../cases/supplemental-items.jsonl) · [83モード / Modes](../../../cases/supplemental-modes.jsonl) · [保存観測 / Preserved observations](../../../evidence/version-comparison-3.2.0/supplement/README.ja.md)

各ディレクトリ名はモードIDです。各モードの `fixture.files` には、元のERB・ERH・CSV・設定のリポジトリ相対パス `path`、ゲーム内パス `destination`、バイト数とSHA-256があります。空のCSVディレクトリは作業コピー作成時に用意します。補助16項目のうち、静的な登録経路・登録名の調査、主台帳と共有するキー条件、既存証拠の対応表の4項目は、項目行に個別の範囲を記録しています。

Each directory is named for its mode. The runner verifies and copies these bytes into the recorded game layout. The item register links the 12 executable items to their 83 modes and states the scope of the four items with no independent run.

## 保存ログの読み方 / Reading saved output

`observations.versions["3.1.0"]` と `["3.2.0"]` の各版に終了値、標準出力、標準エラー、解析ログ、最終履歴、順序つきの履歴スナップショットがあります。生成されなかったログは `null`、空の標準ストリームは0バイトのZIPメンバーです。異常終了時の `stop` は診断コード・メッセージと、報告されたファイル・行を表します。エンジンが位置を出力しなかった診断は `file` と `line` が `null` です。

Each saved stream points to a repository-relative ZIP (`path`), a `member` and its `encoding`. The `sha256` identifies the published bytes. The `raw_sha256` identifies the original capture before replacing an absolute working-directory name with `{game}`. The following example reads the recorded diagnostic at line 9 of the empty-function-name case. Run it from the survey root.

```python
import json
from pathlib import Path
from zipfile import ZipFile

rows = Path("cases/supplemental-modes.jsonl").read_text(encoding="utf-8").splitlines()
modes = {r["id"]: r for r in map(json.loads, rows)}
observation = modes["SUP_LABEL_AT_EMPTY_NO_20261115"]["observations"]["versions"]["3.2.0"]
ref = observation["stderr"]
with ZipFile(ref["path"]) as archive:
    print(archive.read(ref["member"]).decode(ref["encoding"]))
print(observation["stop"])
```

## 再実行 / Replay

```console
python -B harness/playlists/supplemental.py --engine path/to/candidate.pyz --output new-results
python -B harness/playlists/supplemental.py --engine path/to/candidate.pyz --baseline path/to/baseline.pyz --output new-paired-results
```

Python標準ライブラリで83モードを順に実行します。将来版も指定できます。両版の保存観測で一致した終了値と全文を期待値とし、文字コードを解釈したうえで改行と作業パスの表記をそろえます。履歴スナップショットは生成順で照合します。各モードの実行上限は `fixture.timeout_seconds` に記録されています。期待値との差・タイムアウト・文字コードエラーがあればCLIは非ゼロで終了します。

Each run writes the exit code and decoded output to `results.jsonl`, counts to `summary.json`, and raw streams and generated game logs under the role and mode directory. With a baseline, the report also compares the two supplied engines directly. A matching nonzero game exit can satisfy a case that expects a diagnostic.

