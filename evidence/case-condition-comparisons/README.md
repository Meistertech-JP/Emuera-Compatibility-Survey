# 実行条件と比較観測 / Run conditions and compared observations

## 日本語

サーベイブラウザの各ケースから、保存された本家観測、比較に使った入力、公開PyEmuera 3.0.0と開発候補の再実行記録を参照できます。差異の履歴判定と、再実行で確認した比較範囲は、ケースのJSONに記載しています。再実行ログのリンクに版と出力種別を表示します。出力が同一バイトの場合は1つのリンクに両方を表示します。保存時のメンバー名は来歴情報です。実ファイルは各項目の path を参照してください。再実行の記録には、保存本家ログとの比較で確認できる範囲を記載しています。

展開ルートから `python evidence/case-condition-comparisons/check.py .` を実行すると、ケースID・履歴判定・リンク先ファイルのSHA-256とサイズを検証できます。

## English

Each case in the survey browser links to archived Native observations, comparison inputs, and replay records from PyEmuera 3.0.0 and the development candidate. The case JSON records the historical verdict and the scope of the follow-up comparison against archived Native observations. Replay links identify the engine version and output channel. When the bytes are identical, one link names both versions. Archived member names record provenance. Use the linked path to retrieve the included file.

From the extracted survey directory, run `python evidence/case-condition-comparisons/check.py .` to verify case IDs, historical verdicts, and the SHA-256 and size of linked files.


## 保存条件からのCLI再実行 / Replay from archived inputs

`replayable-cases.json` のケースは、展開先から次のコマンドで保存済みPyEmuera観測を再照合できます。比較対象は記録済みのCLI終了コード・出力で、本家の保存観測と比較した範囲は各ケースのJSONにあります。Windows CPython 3.12.10の記録です。異なる端末・OS・文字コードの出力はバイト一致の条件が異なる場合があります。

For a case listed in `replayable-cases.json`, run the command below from the extracted package. The command compares the recorded PyEmuera exit code and output bytes. The case JSON describes the comparison against archived Native observations. The reference environment was Windows CPython 3.12.10. Byte equality may depend on platform and output encoding.

```powershell
python -X utf8 -B evidence/case-condition-comparisons/replay.py --case P04ESC01 --pyz <PyEmuera-3.0.0.pyz> --out <new-directory-outside-the-package>
```

複数の入力条件があるケースは、比較欄の条件名を `--condition` で指定します。たとえば `SELECT270_P3` の `ZZ270_MISSING` と `ZZ270_ORPHAN` は別々に実行します。比較欄に条件が1つだけ記録されている場合は省略できます。

For cases with multiple recorded fixtures, use `--condition` with the name shown in the comparison. For example, run `ZZ270_MISSING` and `ZZ270_ORPHAN` separately for `SELECT270_P3`. The single recorded condition is selected automatically when its name is omitted.

`TEXTIO_PARENT_NORMAL_*` の4ケースでは、生成した `txt07.txt` も保存済みの原バイトと比較し、再実行の出力先に `txt07.bin` として残します。

For the four `TEXTIO_PARENT_NORMAL_*` cases, the runner also checks the bytes of the generated `txt07.txt` and records them as `txt07.bin` in the replay output directory.


## 追加照合の保存観測 / Follow-up observations

追加の133ケースでは、ブラウザにケース別の観測値を表示し、手順の記録や調査時に登録された入力、
保存出力をたどれるようにしています。ケースごとのJSONに原比較票のSHA-256と抽出位置を記載しています。
保存観測の照合には冒頭の `check.py` を使います。再実行用コマンドの対応範囲は
`replayable-cases.json` を参照してください。観測範囲と旧判定は各ケースに記載しています。

For 133 additional cases, the browser shows selected observations and links to registered inputs and
saved outputs where available. The case JSON records the source receipt SHA-256 and selection pointers.
Use `check.py` to verify the linked preserved evidence. See `replayable-cases.json` for cases that use
the packaged command-line replay. The observation scope and historical verdict are recorded per case.

## SETCOLOR / SETBGCOLOR

15条件の[原入力・設定・本家ログの索引](../priority-multi-condition-inputs-176/index.json)で、`member` は原保全アーカイブ内の場所、`public_member` はこの配布物を展開したルートからの相対パスです。各 `public_member` のSHA-256は同じレコードの `sha256` と一致します。複数条件が同じログを出力した場合は、原バイトが一致する同梱ファイルを共有しています。

In the [input, configuration and Native log index](../priority-multi-condition-inputs-176/index.json) for these 15 conditions, `member` identifies the original archive entry and `public_member` is relative to the extracted survey root. The SHA-256 of each included file matches its `sha256` field. Conditions with byte-identical logs share an included file.

## LOADGLOBAL・LOADCHARA・VARSIZEの保存結果 / Saved LOADGLOBAL, LOADCHARA and VARSIZE results

[条件別の証拠索引](../priority-multi-condition-inputs-176/public-evidence.json)と
[保存結果](../priority-multi-condition-inputs-176/observed-conditions.json)を使い、
4ケース10条件の出力マーカー・診断・停止行を保存ログから照合できます。
ZIPを展開したディレクトリで、元の調査ZIPを引数に指定してください。
`--case` と `--condition` を省略すると全10条件を照合します。
`historical_original_references_pending` は、元の調査保全物に登録されている参照のうち、
調査ZIPのファイルに対応付けられていない数です。

The [per-condition evidence index](../priority-multi-condition-inputs-176/public-evidence.json)
and [saved observations](../priority-multi-condition-inputs-176/observed-conditions.json)
cover output markers, diagnostics and stop lines from the retained logs for 10 conditions
across four cases. From the extracted directory, pass the original survey ZIP as the
argument. Omit `--case` and `--condition` to check all 10 conditions.
`historical_original_references_pending` counts historical references that have
no associated file in the survey ZIP. The check reads saved evidence offline.

```text
python -B -X utf8 evidence/priority-multi-condition-inputs-176/verify_public_conditions.py <survey.zip> --case LOADGLOBAL_CORRUPT_TRUNCATION_20261115 --condition tail_truncation
```

## HTMLバッファの命令形式 / HTML buffer statement forms

HTML_GETPRINTEDSTRとHTML_POPPRINTINGSTRの保存比較は、WindowsのPython 3.12.10で、
公開PyEmuera 3.0.0と開発版c038を用いて再実行できます。使用する開発版のSHA-256は
`c038bb8112f30fba6eb6ff530dfbcb589be232487849e445d17e9dd840f4adff` です。
公開版の読み込み時診断、開発版の正常出力、各終了値を同梱記録と照合します。本家の結果は保存ログを参照します。

Replay the HTML_GETPRINTEDSTR and HTML_POPPRINTINGSTR statement comparisons with Python 3.12.10 on Windows,
the public PyEmuera 3.0.0 pyz and the pinned c038 development pyz. The script compares the public version's
load diagnostics, the development version's successful output, and both exit statuses against the archived streams.
Native results remain available in the saved logs.

~~~text
python -I -B evidence/case-condition-comparisons/replay_htmlbuffer.py SURVEY_ZIP PUBLIC_PYZ PYZ_C038
~~~
