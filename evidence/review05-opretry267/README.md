# OPRETRY267 operator readback

The OPRETRY267 inputs replace `STRLENU` with `STRLENSU` in readback statements from the
OPISOLATED263 fixtures. The target expressions, header and configuration of each
fixture were preserved. The default replay checks the retained Emuera logs against the
current Windows and Linux runs. Two reached cases matched their expected values and completion,
and three matched output through the diagnostic, including its stop line and reason.
Five other cases exercised loading and title execution with an uncalled body. The
expressions inside that body remain unobserved.

[Per-case results](receipt.json)

## OPRETRY267の演算子照合

後続OPRETRY267は、OPISOLATED263の読み戻し用コードで `STRLENU` を `STRLENSU` に
変更した試行です。対象式、ヘッダー、設定は元の入力と同じです。保存済みの本家ログと
Windows・Linuxの実行を既定再生で照合しました。対象に到達した5件のうち、2件は値と
完了行が一致し、3件は停止までの出力、停止位置と診断理由が一致しました。
残る5件は関数を呼ばずに読み込みとタイトル処理を行う条件で、その関数内の式は未観測です。

[ケース別の結果](receipt.json)
