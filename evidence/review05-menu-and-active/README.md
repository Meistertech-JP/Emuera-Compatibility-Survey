# Message skipping, key state and window activation

The original [right-click log and input](../remaining-cli-comparison-originals-20261113-17/message-skip/)
cover the expression and command forms of MESSKIP and MOUSESKIP. A single right
click releases WAIT. Each form reads 1 during automatic continuation, then 0
after the timed value input. Both [Windows Tk](windows-right-click.json) and
[Linux Tk](linux-right-click.json) showed that sequence. The Windows log matches
all 26 Native text rows. Linux retains 28 physical rows because two decimal
sentinels wrapped. The comparison recovers only those two adjacent numeric
fragments and checks every other character and row in order. Physical wrapping
and the text of deprecation warnings are outside the case verdict.

In the Emuera source archive, MainWindow.cs lines 335–381 dispatch the right
click, EmueraConsole.cs lines 815–818 and 883–900 apply and end message skipping,
and Creator.Method.cs lines 524–547 read the flag. The fixture and Native log
above are the basis of the state comparison.

The [activation replay inputs](active-fixtures.zip) preserve the archived ERB,
configuration and Native logs for GETKEY, GETKEYTRIGGERED and ISACTIVE. The
[Windows](windows-active.json) and [Linux](linux-active.json) hosts supply
identical activation events and a released key 65. The original bounds,
evaluation counts, return values and result sentinels are compared. This
replay does not measure physical focus changes, keypresses or host polling
rates. The original case verdicts remain in the historical catalog.

## メッセージスキップ・キー状態・ウィンドウのアクティブ状態

[本家の右クリック記録と入力](../remaining-cli-comparison-originals-20261113-17/message-skip/)
はMESSKIPとMOUSESKIPの式形式・命令形式を含みます。右クリック1回でWAITが解除され、
自動継続中の読取値は1、時間制限付きの値入力後は0でした。
[WindowsのTk](windows-right-click.json)と[LinuxのTk](linux-right-click.json)で同じ処理の
継続と読取値を確認しました。Windowsのログは本家と全26行一致しました。Linuxは
番兵値の数字が2箇所で折り返され、物理行は28行です。この2箇所だけで隣接する数字を
つなぎ、残る文字と行の順序を照合しています。折り返し位置と廃止予定の警告文言は
ケースの判定範囲外です。

本家ソースのMainWindow.cs 335–381行が右クリックを処理し、EmueraConsole.cs
815–818行および883–900行がスキップを開始・解除します。Creator.Method.cs
524–547行の2関数が同じ状態を読みます。状態照合の根拠は、上記のfixtureと本家ログです。

[アクティブ状態の再生入力](active-fixtures.zip)にはGETKEY、GETKEYTRIGGERED、ISACTIVEの
元のERB・設定・本家ログを収録しました。[Windows](windows-active.json)と
[Linux](linux-active.json)の再生ホストは、同じアクティブ状態の遷移とキー65が離された
状態を与えます。境界値、式の評価回数、戻り値、結果の番兵値を照合しました。
実際のフォーカス切替、キー押下、ホストのポーリング回数は再生範囲外です。
元の判定は履歴に保持しています。
