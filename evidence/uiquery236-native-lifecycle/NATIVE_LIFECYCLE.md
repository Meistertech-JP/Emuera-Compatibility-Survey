# UIQUERY236 の本家描画とボタン入力

命令形式の C38 と式形式の C37 を、本家 Emuera1824+v24 の隔離ウィンドウで再実行しました。[比較票](../graphics-38-cases-20261117/cases.json)の判定はそのまま参照できます。

- 元の座標と描画順序を使用し、各命令直後にログ保存と観測用の入力待ちを追加しました。入力で変わる RESULT は待ちの前後で復元しました。式形式は各段階で `V=1 R=701`、命令形式は `V=1 R=1` で、最終状態を含む選択行は両方とも保存原票と一致しました。
- 元の座標で画像を緑に塗る追加実行でも、8段階すべてで画面のクロップ内に緑は現れませんでした。本家ソース `EmueraConsole.cs` の描画位置は `y + クライアント高さ - 画像高さ` です（1285～1290行）。元の配置は `y=12`、高さ3のため、画像の上端が表示領域の下端から9ピクセル下に来ます。また、幅4のボタンマップの水平範囲に `x=11` のボタンは含まれません（1611～1631行）。
- 表示域内に各画像を置き、ボタンマップに番号1を書いた対照では、背景2点とボタンの追加を確認しました。`CBGREMOVERANGE(-1,1)` 後はボタンの12ピクセルのみ残り、選択時に緑からマゼンタへ変化しました。隔離ウィンドウへのクリックで両形式とも `INPUTMOUSEKEY` が解除され、`RESULT:0…4` は `1,1048576,1,-2,1` を返しました。`CBGCLEARBUTTON` 後、両色は画面から消えました。
- 後続の `CBGREMOVEBMAP` と `CBGCLEAR` では直前から画面に対象画像がないため、各命令固有の描画効果はこの順序から識別できません。両命令の戻り値と後続処理への到達は確認済みです。PyEmuera 3.0.0 の記録は対象命令に到達する前の読み込み拒否です。

[観測索引](index.json)には元fixture・設定・本家exeとC#ソースのSHA-256、各段階の色別ピクセル数を記録しています。[観測ZIP](observations.zip)には使用したERB、設定、元の保存形式のログ、所有ウィンドウの描画領域を切り出した画像があります。

## Native rendering and button input

Both forms were rerun in an isolated Emuera1824+v24 window. The expression form preserved `RESULT=701` and returned 1 at every step. The command form returned 1 and wrote `RESULT=1` at every step. The selected log rows, including the final state, match the archived comparison.

No green pixels appeared in the captured area at the original coordinates, even when the bitmap was painted green. The pinned Native source places the three-pixel-high image nine pixels below the client area and the four-pixel-wide button map excludes the original `x=11` position. In a separate visible control, removing depths −1 through 1 left only the button. It changed from green to magenta on hover, and a click released `INPUTMOUSEKEY` with `RESULT:0…4 = 1,1048576,1,-2,1`. Clearing buttons removed the remaining pixels in both forms.

The display was already clear before the final two operations, so their distinct visual effects cannot be isolated in this sequence. Their return values and continuation are recorded. PyEmuera 3.0.0 stopped while loading this fixture before reaching the operations. See the [observation index](index.json), [original comparison](../graphics-38-cases-20261117/cases.json), and [logs, fixtures, and cropped captures](observations.zip).

### Replay on Windows

From the extracted survey repository root, provide the survey ZIP, the unchanged Emuera1824+v24 distribution and a directory for the shared lock. Use a new output directory for each mode.

```powershell
python -B evidence/uiquery236-native-lifecycle/replay_native_lifecycle.py . $surveyZip $nativeZip $lockDir lifecycle-original
python -B evidence/uiquery236-native-lifecycle/replay_native_lifecycle.py . $surveyZip $nativeZip $lockDir lifecycle-colored --color
python -B evidence/uiquery236-native-lifecycle/replay_native_lifecycle.py . $surveyZip $nativeZip $lockDir lifecycle-visible --positive
```

Windows の再実行では、公開ZIP、本家の原本ZIP、共有ロックのフォルダーを指定します。各出力名は新規フォルダーにしてください。操作は隔離デスクトップ上の所有ウィンドウに送信します。

## マップ除去と全消去の表示対照

元ケースと同じ設定で、表示内に緑の画像ボタンと赤の背景を置いた対照を、式形式・命令形式で各1回実行しました。背景とボタンを置いたまま `CBGREMOVEBMAP` を呼び、その後に `CBGCLEAR` を呼びました。両形式で赤の背景は1,200→1,200→0画素、緑のボタンは7,000→6,384→0画素でした。式形式は各関数が1を返し、`RESULT=701` を保持しました。命令形式は `RESULT=1` を書き、`V=702` を保持しました。元の画面外配置の判定は維持し、対照にはクリック操作を含めません。

[対照のERB・設定・原ログ・描画領域のクロップ](visible-removal.zip)

## Visible control for map removal and background clear

With the original configuration, a separate visible control put a green image button and a red background inside the viewport. Each form was run once. Both showed red pixel counts of 1,200 → 1,200 → 0 and green counts of 7,000 → 6,384 → 0, measured before removal, after `CBGREMOVEBMAP`, and after `CBGCLEAR`. The expression form returned 1 and preserved `RESULT=701` for both calls. The command form wrote `RESULT=1` and preserved `V=702`. The historical verdict for the original off-screen placement is retained. No click was included in this control.

[Control fixture, configuration, logs, and rendering-area crops](visible-removal.zip)

### 保存観測の検証と再実行 / Saved verification and replay

```powershell
python -B evidence/uiquery236-native-lifecycle/replay_visible_removal.py --check-archive evidence/uiquery236-native-lifecycle/visible-removal.zip .
python -B evidence/uiquery236-native-lifecycle/replay_visible_removal.py . $surveyZip $nativeZip $lockDir lifecycle-visible-removal
```
