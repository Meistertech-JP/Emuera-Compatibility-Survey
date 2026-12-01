# 固定入力103件の保存ログ照合 / Saved-stream comparison for 103 cases

## 日本語

当時の本家ログと、固定入力を使った公開3.0.0・現行3.1.0.dev1の206回の再実行を照合しました。[ケース別結果](index.json)にログ行、出力ハッシュ、比較項目があります。本家のマーカーは102件、停止行と診断は43件で確認できます。現行のマーカーと停止行は全件一致し、診断原文は42件が一致しました。読み取り専用の保存スロットを削除するケースでは、両版の停止行と本家・現行の拒否理由を記録しています。現行はJSON保存形式が使うパスを表示します。

ASSERT02の本家の開始マーカーは同じ実行のデバッグコンソールにあります。NESTEDSELECT01では、本家のデバッグログとCLIの標準エラーを比較しました。過去の起動条件の確定範囲は元ケースに記録しています。

## English

[Per-case results](index.json) bind the saved Native logs and the outputs recorded during 206 local replays of public 3.0.0 and current 3.1.0.dev1. Each result shows the output hashes and the selected line positions. The current build matches the ordered markers in all 102 applicable cases and the stop lines in all 43 applicable cases. It matches 42 diagnostic messages verbatim. The read-only deletion diagnostic reports the JSON backend's filename while preserving the stop line and rejection reason.

ASSERT02 takes the start marker from the Native debug console produced by the same run. NESTEDSELECT01 compares the Native debug log with CLI stderr. The original case records describe how much of the historical launch can be established.

## 再検証 / Verification

このZIPを展開し、ルートから実行します。Pythonの出力ファイル名には未使用の名前を指定してください。比較結果のケースと集計を同梱索引と照合できます。survey_sha256には検証コマンドに指定したZIPの値が入ります。

Extract this ZIP and run from its root. Choose a new output filename. The cases and totals can be compared with the packaged index. The generated survey_sha256 identifies the archive supplied on the command line.

```text
python -I -B -X utf8 evidence/scoped-cli-raw-comparison-103/check.py SURVEY_ZIP evidence/scoped-cli-raw-comparison-103/cli-replay.json OUTPUT_JSON
```
