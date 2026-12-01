# CASE289

元のERBと設定を使い、隔離デスクトップでWAITをクリックにより解除した。本家は指定行で停止し、デバッガーで各値を2回読み取った。PyEmuera両版では同じfixtureを読み込み、空EnterでWAITを解除し、停止したVMから同じ変数を読み取った。各試行の選択変数が一致した。インクリメント条件のA:0は新規に観測した値で、旧画面の曖昧さや元の判定は保持する。

```powershell
python -B evidence/case289-native-postfatal-followup/replay.py --native <exe> --public <3.0.0-pyz> --candidate <3.1.0.dev1-pyz> --lock-dir <shared-lock> --out <new-output>
```
