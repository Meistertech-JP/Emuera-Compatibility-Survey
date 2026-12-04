# Input and execution boundaries

[Ten case records](conditions.json) compare Emuera with Windows and Alpine
Linux. The comparisons use the archived input and results, plus limited
follow-up observations where the original record stopped early.

- The omitted AWAIT argument allows execution to reach the next line.
- The original P35 screen and input record show the numeric input 42 and
  the printed result 42.
- The PRINTVW check records 17 before the wait. Sending Enter to the owned
  Emuera input window produced AFTERWAIT. The Windows and Linux replays
  matched the output. The derivative fixture adds OUTPUTLOG after the
  marker and before the following input.
- The two character-lookup fixtures cover no registered character and
  one registered character. OUTPUTLOG is inserted after the original
  observation lines in both fixtures.
- The three CLASSIC243 host observations use one Native capture. The
  deterministic replay supplied the recorded 760×461 client size and
  inactive focus state. These comparisons do not measure default sizing
  or active key transitions on the two desktop systems.
- The ASSERT and DEBUGPRINT records use their original debug-enabled
  conditions. The surrogate case compares rejection at the same ERB
  line. The exact diagnostic text and the internal stage are outside that
  comparison.

## 入力と実行の境界

[10ケース](conditions.json)の本家観測を、WindowsとAlpine Linuxの結果と
照合しました。保存観測が途中までだったケースでは、必要な範囲の追加観測を行いました。

- 引数なしのAWAITは次の行まで進みます。P35では入力した整数42が結果に出ます。
- PRINTVWでは画面に17が出ていることを確認し、本家の隔離ウィンドウへEnterを渡すと
  AFTERWAITが出ることを観測しました。派生fixtureには、観測行の後、次の入力の前に
  OUTPUTLOGを追加しています。
- キャラ検索は登録キャラがいない条件と1人いる条件を照合しました。どちらも元の観測行の
  後にOUTPUTLOGを追加しています。
- CLASSIC243の3件には同じ本家ログを使いました。再生時も非アクティブで
  クライアント領域を760×461にそろえています。この条件では、既定のウィンドウサイズや
  アクティブ時のキー遷移は確認していません。
- ASSERTとDEBUGPRINTは元のデバッグ有効条件で照合しました。下位サロゲートのケースは
  同じERB行での拒否を比較し、診断文言と内部の評価段階は対象外としています。
