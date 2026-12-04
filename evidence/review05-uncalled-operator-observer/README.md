# 未呼出の演算子ケースと観測式の停止位置

対象は `OPISOLATED263` の未呼出5条件です。元の入力3ファイルを配布済みの記録とSHA-256で照合しました。本家Emuera 1.824+v24は入力を送らず隔離デスクトップで起動し、診断停止時の自動ログを取得しました。PyEmueraはWindowsの再観測とLinuxの保存済み実行原票を用いました。

全5条件でタイトル処理が `REVIEW BEFORE` を出力し、`REVIEW.ERB` の13行目で観測用の `STRLENU` を式関数として使用したことによる診断が発生しました。停止後のマーカーは出ていません。各条件に本家のログ、PyEmuera両OSの標準出力と標準エラー、照合した値を収録しています。

後続の [OPRETRY267の記録](../opretry267-historical/index.json) では、13行目の観測式を `STRLENSU` に変更しています。未呼出関数の本体はそのままで、タイトル処理が完了して終了するところまで両エンジンで確認しています。元試行の判定は維持し、式そのものの実行結果は未観測のままです。

## Uncalled operator cases and the observer diagnostic

These are five `OPISOLATED263` conditions with an uncalled function. The three original input files were checked against their published SHA-256 digests. Emuera 1.824+v24 ran on an isolated Windows desktop without input. The automatic diagnostic log was captured. The comparisons use a fresh Windows run and retained Linux runs of PyEmuera.

In all five conditions, the title code emitted `REVIEW BEFORE` and stopped at line 13 of `REVIEW.ERB` with the diagnostic for using `STRLENU` as an expression function. The subsequent markers were absent. Each condition includes the Native log, the Windows and Linux PyEmuera streams, and the selected values used in the comparison.

The separate [OPRETRY267 records](../opretry267-historical/index.json) contain the observer correction to `STRLENSU` on line 13. The uncalled function body is unchanged. Both engines completed and exited the title code in that corrected condition. The historical verdict remains intact. Evaluation of the expressions inside the uncalled functions remains unobserved.
