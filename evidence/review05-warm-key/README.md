# GETKEYTRIGGERED after GETKEY / GETKEY直後のGETKEYTRIGGERED

## 日本語

元の `COLD.ERB` は、待機後の各ブロックで同じキー65を `GETKEY`、`GETKEYTRIGGERED`、`GETKEY`、`GETKEYTRIGGERED` の順に読みます。読み取り中に待機を挟みません。本家は両関数で共有のトグル履歴を更新します。直前の `GETKEY` と状態が同じ場合、押下中も直後の `GETKEYTRIGGERED` は0です。[本家C#の評価](../../reference/native-source/GameData__Function__Creator.Method.cs.html#L4056)・[Win32 GetKeyState](https://learn.microsoft.com/en-us/windows/win32/api/winuser/nf-winuser-getkeystate)

独立した本家2走行の出力は原バイトが同じです。入力後は19ブロックで押下 `1,0,1,0`、続く2ブロックで解放 `0,0,0,0` を観測しました。4回ずつの引数評価、入力前の解放とフォーカス、最後のRESULT・入力結果も原票にあります。[元のERB・設定・本家原票への参照](../role-and-key-archived-observations/index.json)

WindowsのPyEmuera 3.2.0実プロセスに元のERB・設定と `ONEINPUTS` の文字 `A` を用い、保存本家ログで分かる押下・解放列を再生しました。保存ログから低位ビットは特定できないため、押下中に0の場合と1の場合を別々に試し、どちらも選定27行が本家に一致しました。保存された安定状態での命令の結果を比較しました。物理キー入力、物理的な押下時間、読み取り間で状態が変わる条件にはこの判定を適用しません。[Windowsの照合とキー状態列](windows-comparison.json)

## English

The fixture reads key 65 four times in each block, in the order `GETKEY`, `GETKEYTRIGGERED`, `GETKEY`, `GETKEYTRIGGERED`, with no wait between reads. Native updates the same toggle history from both functions. When the key state is stable across that pair, `GETKEYTRIGGERED` returns 0 even while the key is down. [Native C# evaluation](../../reference/native-source/GameData__Function__Creator.Method.cs.html#L4056) · [Win32 GetKeyState](https://learn.microsoft.com/en-us/windows/win32/api/winuser/nf-winuser-getkeystate)

Two saved Native logs have identical bytes. After the input, each log records 19 held blocks `1,0,1,0` followed by two released blocks `0,0,0,0`, together with four argument evaluations per block, focus and released reads before the input, and the final input and RESULT values. [Original ERB, settings and log references](../role-and-key-archived-observations/index.json)

A Windows PyEmuera 3.2.0 process ran the archived ERB and settings and submitted `A` to `ONEINPUTS`. The replay supplied the recorded held and released states, with two controls for the unknown low bit while held. Both matched the same 27 selected Native lines. The comparison covers the ERB result under stable recorded states. Physical keystrokes, hold duration and a state change between individual reads are outside this observation. [Windows comparison and state samples](windows-comparison.json)
