# Array results, input whitespace and RESETDATA

The [batch report](batch-summary.json) records five case-bound comparisons from
Windows and Alpine Linux. Each complete UTF-16 output log matched the saved
Emuera log byte for byte. The per-case Native projection links the original
fixture, configuration, input where applicable, and output hash.

- ARRAYCOMMANDNORMAL01 and ARRAYRANGENORMAL01 check the sum, maximum and minimum for
  both a local array range and a character array range. The Native launch included
  its default configuration and an empty CSV directory. The replay uses the same
  ERB with the CLI defaults and supplies `0` after the observed log window.
- P36EMPTY02 and P36SPACE02 check `INPUTS` and `STRLENS` with empty input and three
  ASCII spaces. The replay preserves the three-space line and both bracketed values.
- RESETGLOBAL198_RESETDATA_VARIABLES checks variables, character count, and style
  before RESETDATA, after it, and after repeating it. The replay matches both
  `STYLE=0` markers after the resets.

The comparison window ends with the saved output log. The evidence does not
establish Native exit or equivalence for the remainder of either waiting case.

## 配列範囲の計算、空白の入力、RESETDATA

[実行記録](batch-summary.json)に、WindowsとAlpine Linuxで照合した5ケースを掲載しています。
UTF-16出力ログ全体は、両OSとも保存済みの本家ログと原バイトで一致しました。
ケース別の本家記録から、元の入力ファイル、設定、入力テープがある場合はその内容、出力のSHA-256をたどれます。

- ARRAYCOMMANDNORMAL01とARRAYRANGENORMAL01は、ローカル配列とキャラクター配列の範囲について、
  合計・最大値・最小値を確認しています。本家は既定の設定と空のCSVフォルダーで起動しました。
  再生側は同じERBをCLIの既定設定で実行し、観測ログの出力後に `0` を入力します。
- P36EMPTY02とP36SPACE02は空入力と半角スペース3個を使い、`INPUTS` の値と `STRLENS` の長さを確認しています。
  半角スペースだけの行と括弧内の空白を、そのまま照合しています。
- RESETGLOBAL198_RESETDATA_VARIABLESはRESETDATAの前・後・再実行後の変数、キャラクター数、表示スタイルを確認しています。
  リセット後の2か所で本家の `STYLE=0` と一致しました。

観測範囲は本家の保存ログまでです。待機ケースのその後の挙動と本家の自然終了はこの記録では確認していません。
