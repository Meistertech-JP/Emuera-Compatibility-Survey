# ONEINPUTS and a real Windows key press

The Windows reference Tk GUI ran each original ERB in a separate process.
The GUI began unfocused. After the original fixture reached ONEINPUTS with
the test window in the foreground, the operating system delivered one A
press and release. The original input desktop was restored in both runs.
The Engine SHA-256 is recorded in each receipt.

| Order | GETKEY and GETKEYTRIGGERED results | GUI evidence |
| --- | --- | --- |
| GETKEY first | `1, 0, 1, 0` | [Log](G_FIRST/gui.log) · [Receipt](G_FIRST/receipt.json) |
| GETKEYTRIGGERED first | `1, 1, 0, 1` | [Log](T_FIRST/gui.log) · [Receipt](T_FIRST/receipt.json) |

The two archived [Native logs and input hashes](../active-key-original-historical/index.json)
show the same initial inactive sample, wait marker, A input, argument
evaluation count, selected RESULT slots, and completion marker. Each
stored log keeps its physical line breaks. The comparison joins the two
visual rows of the initial marker in the smaller Tk viewport, confirmed
by the matching logical line ID in the capture. The classic console is a
separate host condition.

For a manual check, start the reference GUI on a clean copy of the original
fixture with an idle test window initially in the foreground. After
`COLD_INITIAL_ZERO VALUE=0`, bring the game forward. When the input field
reaches ONEINPUTS, type a single uppercase A. Check `emuera.log` against
the appropriate archived observation. Confirm the initial and final
focus samples as well as the return values.

## Windows実キー入力によるONEINPUTSの確認

元のERBを各1プロセスで、Windowsの参照Tk GUIで実行しました。最初に非前面の状態を確認し、
対象ウィンドウを前面にしてONEINPUTSを待ち、OS経由でAキーを1回押して解放しました。
両経路で元のデスクトップへ復帰しています。

本家の保存原票と、非前面時の値、入力待ち、Aの受付、4回の評価と戻り値、
RESULTの選定要素、完了マーカーが一致しました。入力前に狭いTk表示領域で
折り返した最初のマーカーは、採取した論理行IDが同じであることを確認して
値の比較時だけ連結しました。生ログには折り返しを残しています。
CLIのクラシックコンソールは別条件です。

手動で再現する場合は、新しい作業用コピーで参照GUIを起動し、検証用の待機ウィンドウを先に前面にします。
`COLD_INITIAL_ZERO VALUE=0` の後にゲームを前面にし、ONEINPUTSの入力待ちに
大文字Aを1回入力します。照合値は上の表と [本家保存原票の索引](../active-key-original-historical/index.json) を参照してください。
