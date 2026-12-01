# CSVNUM and PRINTDATA wait observations / CSVNUMとPRINTDATA待機の観測

The 45 CSVNUM cases pair the original inputs with two archived Native logs, the archived public 3.0.0 stdout and fresh runs on both PyEmuera versions. Every 3.0.0 stdout and process exit value matches the saved public record. The 3.1.0 candidate agrees with the selected successful values in one case and the ordered markers, stop line and diagnostic in 40 cases. Four original cases have setup limits and retain their historical unverified verdict. The Native process exit and the 3.0.0 archived stderr are unavailable. Two split lines in the archived Native display are joined at the recorded boundaries when comparing the selected markers.

CSVNUM 45件を、原入力、本家の保存ログ2本、公開3.0.0の保存stdout、PyEmuera両版の再実行に結び付けています。公開3.0.0のstdoutと終了値は全件で保存記録と一致しました。開発候補では正常1件の値と、異常40件のマーカー順・停止行・診断本文が一致しました。原条件の準備に制約がある4件は歴史判定の未検証を維持しています。本家の自然終了と公開3.0.0の当時のstderrは観測に含めていません。マーカー比較では、記録された2行の画面折り返しを該当箇所で連結しています。

For seven PRINTDATA-family waits, the recovered public 3.0.0 receipts prove that the original input was one LF byte. The preserved prompt prefixes and receipt digests are included. The new same-input replays reproduce the saved public result, and their streams match the earlier CRLF replays. No Native key sequence is inferred from the public-engine receipt.

PRINTDATA系の待機7件では、保存した公開3.0.0の起動票から元の入力がLF 1バイトだったことを確認できます。待機時の出力と送信原票のハッシュを収録しています。同じLFを用いた再実行で公開版の保存結果を再現し、前回CRLFで再実行したときと同じ出力を得ました。本家側のキー列は別の観測です。

To verify both collections / 両コレクションの参照ファイルを検査する

    python evidence/csvnum-original-results/check.py <survey.zip>

## Windows CLI replay / WindowsでCLIを再実行

Use the [shared CSVNUM and PRINTDATA replay command](../csvnum-original-results/README.md).

[CSVNUM・PRINTDATA共通の再実行コマンド](../csvnum-original-results/README.md)を使えます。
