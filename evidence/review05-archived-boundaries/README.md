# Archived execution boundaries

[The nine case records](conditions.json) link to the original Emuera input
and output. The identified PyEmuera build ran the same fixtures under
CPython on Windows and Alpine Linux.

- The numeric assignment stops at line 14. The array values and auxiliary
  state read by the Native debugger match at that point.
- The training trace includes the original value 701 on entry to EVENTTRAIN
  and the completion marker. The nested SELECTCASE debug markers match.
  The original SELECTROLE284 case also includes the fallback fixture. Its
  ERB, configuration and Native log are byte-identical to those used by
  [PILOTSELECT15_REVIEW05_READBACK](../review05-debug-level-select/PILOTSELECT15/native.json).
  The Windows and Alpine runs match the values `ELSE=20` and `NOMATCH=7`
  recorded before the input wait. The two fixtures retain separate runs.
- The eight background operation results and final state match in the
  original method-form fixture. The observations concern ERB-visible state.
- The two window-dimension cases use the dimensions reported by Emuera
  (760×461) in the replay host. These checks cover the resulting ERB values.
  Actual default viewport sizes and console geometry depend on the host.
- The original CONVERT observer stops inside the function at OUTPUTLOG.
  The original routing fixture stops at line 71 on the oversized token,
  after six matching conversion results. A separate fixture using subtraction
  reaches the final two conversions and completion. The Unicode observer
  stops at line 12 when it calls the STRLENU command as a function. Its
  successor uses a valid observer for the slice values.

## 保存済み経路の実行境界

[9件の記録](conditions.json)から、本家の元入力と出力を確認できます。
記載したPyEmueraビルドで同じfixtureをWindowsとAlpine LinuxのCPythonから実行しました。

- 数値代入は14行目で停止しました。本家デバッガーで読んだ配列要素と変数が一致しました。
- TRAINではEVENTTRAINでの値701から完了までを照合しました。入れ子のSELECTCASEでは
  デバッグの出力順を確認しました。元のSELECTROLE284ケースに含まれるフォールバックの
  ERB、設定、本家ログは、[PILOTSELECT15_REVIEW05_READBACK](../review05-debug-level-select/PILOTSELECT15/native.json)
  で使ったものとバイト単位で一致します。WindowsとAlpineの実行では、入力待ち前に
  記録された値 `ELSE=20` と `NOMATCH=7` が一致しました。2つのfixtureの実行記録は個別に確認できます。
- 背景関連の8操作は、命令形式の元fixtureで実行し、戻り値と最終状態を照合しました。
  比較対象はERBから観測できる状態です。
- ウィンドウ寸法の2件は、本家の記録値760×461を再生ホストに与え、ERBでの読取値を
  照合しました。実際の既定寸法やコンソール領域はホストに依存します。
- CONVERTの元の観測用ERBは、関数内のOUTPUTLOGで停止しました。もう一方の経路は
  先行する変換6回が一致し、71行目の整数リテラルで停止しました。減算式に直した
  別fixtureでは最後の変換2回と完了まで一致しました。Unicode観測用ERBは
  12行目でSTRLENUを関数として使ったため停止しました。切り出しの値は呼び出しを
  修正した別の後続ケースに記録しています。
