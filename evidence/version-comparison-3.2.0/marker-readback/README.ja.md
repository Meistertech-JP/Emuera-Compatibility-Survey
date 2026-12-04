# PyEmuera 3.1.0・3.2.0 のケース別出力行の再照合

主比較の初回集計で `fixture_observation_only` だった1,371件を対象とした。保存された歴代の観測行が、同じケースに割り当てられた同じ `run_key` の PyEmuera 3.1.0 と 3.2.0 の両方に出たかを調べた。対象は主比較2,301ペアの既存記録で、今回の作業にゲームの新規実行は含まれない。

| 照合結果 | 件数 |
| --- | ---: |
| 両版でケースに帰属できる行を確認 | 732 ID |
| 上記に含まれる、開始・入力前の行または診断文だけを確認したもの | 260 ID |
| 採用条件を満たす行を確認できなかったもの | 639 ID |
| 一致があったケースと起動条件の組 | 773 組 |
| 組ごとに重複を除いた一致行 | 3,858 行 |

## 収録物

- [extra-markers.jsonl.gz](extra-markers.jsonl.gz) を展開すると UTF-8 の `extra-markers.jsonl` を得る。1レコードが `case_id` と `run_key` の1組に対応する。`markers` は一致行、`matches` は各行の出典・帰属理由・両版の実ログ位置を持つ。
- [cohort.json.gz](cohort.json.gz) は照合前の対象IDと各IDに割り当てられた起動キーを収める。後日分類名が更新されても、この対象集合から再検査できる。
- [manifest.json](manifest.json) は2版の pyz、原票、比較対象の実行レシート、歴代の出典546ファイルの SHA-256 と集計値を収める。[verify.py](verify.py) はこれらの原票と出典を読み合わせる。[extract.py](extract.py) は照合規則を実装する。

## 行の採用条件

1. ケース自身の比較票、ケース目録が指す保存出力、補足資料の対象レコードから観測行を取り出す。複数ケースの共有資料では、対象ケースとの対応をたどれる箇所を使う。
2. `executions.zip` の `pairs.jsonl` から割り当て済みの完了ペアを引き、両版の `stdout`、`stderr`、`.pyemuera/logs/emuera.log` を読む。改行を行境界として扱い、空白、大小文字、文字幅はそのまま比較する。UTF-16 の BOM、UTF-8、CP932 に対応する。公開原票の全行には両版で一致した共通の出力チャネルがある。
3. ロード表示、共通バナー、裸の数値、汎用の開始・終了行、スタック位置などを除く。別の ERB ファイル集合の起動でも同じ行を観測した場合は採用しない。同じ ERB ファイル集合で複数のケースを扱う場合は、他ケースに帰属しない選択済み観測行、または他ケースと区別できるID由来の文字列を求める。単独ケースの保存出力では、行と原票のケース帰属も確認する。

`source_path` は調査ツリー相対パス、`source_pointer` はその JSON 内の位置を示す。テキスト原票ではポインターは空で、`source_line` が1始まりの原票行番号になる。JSON の場合はポインターが指す文字列内での行番号になる。`catalog_pointer` は必要に応じて `cases/cases.jsonl` の当該ケースから出典に至る位置を示す。`hits` は版ごとにチャネル名、1始まりの行番号、バイト列の SHA-256、デコードに使った文字コードを持つ。

この原票が裏付けるのは指定行の出力までである。例えば `TONEINPUTSEMPTY01` の `READY_TONEINPUTS_EMPTY` は入力待ち直前までの観測である。`observation_type` の `before_or_start` と `interpreter_diagnostic` は開始前後や診断の語形に基づく区分であり、`observed_output` も命令完走を保証しない。共有画面の全値・後続分岐・GUI描画・本家の再実行は検査範囲外である。639件には短い出力、他ケースと重なる行など、帰属を絞れなかった場合も含む。

## 検査コマンド

調査ツリーのルートで、Python 3.9 以降の標準ライブラリを使用する。

```console
python -B -S evidence/version-comparison-3.2.0/marker-readback/verify.py .
```

検査では対象IDと起動キー、歴代の出典、両版の実行レシートと記録済みバイト列を再読し、原票にあるすべての行番号と一致行を照合する。成功時の出力は次のとおり。

```text
{"case_run_pairs": 773, "cohort_ids": 1371, "diagnostic_or_before_only_ids": 260, "matched_ids": 732, "matched_lines": 3858, "unmatched_ids": 639}
Verified historical sources and both archived CLI receipts.
```

展開後の `extra-markers.jsonl` の SHA-256 は `f165e840eb73443b1d5cd5dd0573902c61246f616a8d4133fecd91ee732a64fc`。抽出そのものを再現するには、書き込み可能な既存のディレクトリを出力先に指定する。

```console
python -B -S evidence/version-comparison-3.2.0/marker-readback/extract.py . OUTPUT_DIRECTORY --cohort evidence/version-comparison-3.2.0/marker-readback/cohort.json.gz
```
