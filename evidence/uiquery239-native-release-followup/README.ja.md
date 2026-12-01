# INPUTMOUSEKEY

元のfixtureを本家で変更せず2回実行した。入力なしの有限観測の後、隔離した表示領域へクリックを送り、RESULTの0〜4番にイベントが入り、5番とRESULTSは初期値を保持した。リンクしたPyEmueraの実行記録で各版のCLI停止位置を確認できる。本家のDONE239を観測した後、隔離プロセスを終了した。

```powershell
python -B evidence/uiquery239-native-release-followup/replay.py --native <exe> --lock-dir <existing-shared-lock-directory> --out <new-output-directory>
```
