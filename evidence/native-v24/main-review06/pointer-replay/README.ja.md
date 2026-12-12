# マウス座標4件の再現

[English](README.md)

対象は UIQUERY237 の MOUSEX と MOUSEY の式形式・命令形式です。入力の条件キー、本家ログ、実行物のSHA-256は[索引](index.json)にあります。[当時の座標・ログ](../alternate-captures.zip)の pointer/ に、WindowsとLinuxの観測と本家の画面位置を保存しています。

[X座標の派生ERB](native-x.ERB)と[Y座標の派生ERB](native-y.ERB)は、本家のウィンドウ位置を測ったときの原バイトです。採取時は元の式形式のfixture両方のERB名に同じバイト列を配置し、最後の OUTPUTLOG の後にある QUIT を WAIT に変えました。再実行時は、元の再生リストから同じ変更結果になることを照合します。命令形式の2件にも同じ変更を作業コピー上で適用し、停止前の値を採取します。

Survey ZIPと対応するPyEmuera 3.2.0のruntime ZIPを別のフォルダーに展開します。Tcl/Tkが使えるPythonで、Surveyの展開先から次を実行してください。out には新規フォルダーを指定します。

    python -B -X utf8 evidence/native-v24/main-review06/pointer-replay/replay.py --runtime ../PyEmuera-3.2.0-runtime --out ../pointer-results

Windowsでは同梱の本家EmueraとPyEmueraの参照GUIを隔離デスクトップで順番に起動します。デスクトップは切り替えず、キーやマウスイベントは送りません。Linuxでは実Tkを動かせるディスプレイが必要です。必要に応じて Xvfb を使い、本家の比較には同梱のWindows観測を参照します。別のSurvey作業ツリーと実行を排他にする場合は、共通の既存ディレクトリを --lock-dir で指定します。

座標は各ウィンドウの位置と高さに依存します。本家では取得したクライアント領域から座標を計算し、参照GUIではホスト応答と画面の高さを使って縦座標を照合します。各ケースで2回の値、A=0、完了マーカーと、式形式が RESULT=701 を保持し、命令形式が RESULT に座標を格納することを確認します。

report.json とケース別フォルダーに、ウィンドウ座標、表示ログとGUI通信記録が出力されます。本家の採取範囲は最後の WAIT までです。
