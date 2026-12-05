# 主シナリオの停止診断

[English](README.md)

主シナリオ199件で、同じ入力に対応するEmuera 1.824+v24の保存ログを使い、停止位置と診断本文を照合しました。ログはファイルのSHA-256と行番号で参照しています。本文から本家ログの前置き `エラー内容：` を取り除き、残る文字列を空白も含めて比較しました。

修正前のpyz `e994fe63…` ではWindowsで23件の診断本文に差がありました。修正後の同じpyz `6c10574b…` をWindowsとLinuxで実行した結果、199件すべてで停止位置と診断本文が一致しました。最初の照合では、選定した出力行まで177件が一致しました。

残る22件のうち13件は、該当する出力が元のERBの `PRINTFORML` で1行ずつ生成されることを確認しました。本家ログで折り返された箇所の2行を個別に指定し、空白を一切変えずにつないで両OSの保存出力と比較しました。対象の30行が一致し、確認済みは190件になりました。[折り返しの照合結果](confirmed-wraps.jsonl)

残る9件は、読み込み警告と警告対象のERB行を照合に加えました。REF引数の型と次元数の警告2件を修正したpyz `efe39c0c…` をWindowsとLinuxで実行し、9件とも警告から停止まで一致しました。上の190件は先行ビルドの結果です。[読み込み警告の照合結果](confirmed-load-warnings.jsonl)

[Windowsのケース別結果](windows-cases.jsonl) · [Linuxのケース別結果](linux-cases.jsonl) · [実行環境・SHA-256と集計](summary.json)

リポジトリのルートから、対象ケースを指定して実行できます。保存済みの本家ログを比較に使用します。全199件を選ぶ場合は、ケース別結果の各 `id` を `--case` で繰り返し指定してください。

```console
python -B -X utf8 tools/replay_survey.py main --engine ../PyEmuera.pyz --output ../main-stop-replay --case CARRAY_CURRENT_MAXCARRAY_CMD_END_OVERRUN_20261115
```
