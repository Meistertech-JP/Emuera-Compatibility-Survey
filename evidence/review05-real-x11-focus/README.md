# Original key and focus tests in Linux Tk

The three original ERB fixtures and their configurations were checked against
the [archived released-key inputs](../active-key-original-historical/index.json)
and the [archived focus input](../active-real-original-historical/index.json).
The same PyEmuera executable ran under CPython 3.14.10 and PyPy 8.1.1 on Alpine
Linux with Tk 8.6.17, Xvfb and Openbox. The X11 server confirmed the actual
focus and that A stayed released. The test sent no keys.

| Route | Original scenario IDs | Compared lines per interpreter |
| --- | ---: | ---: |
| GETKEY with A released | 2 | 8 |
| GETKEYTRIGGERED with A released | 2 | 8 |
| Window focus change with key queries | 7 | 20 |

All selected lines match the archived Native output. The third route moves
focus from a separate owned process to the game and back. The stored logs
retain the initial activation and polling messages. Before comparing, the
selector skips the Native startup-only foreground line for the third route
and separates the number of activation polls for the first two routes.
The Windows reference GUI also matched all three routes and the same
36 selected lines. For the shared route, foreground was transferred
between the game and an idle window in a separate owned process. The raw
game log was complete before the original desktop was restored. The
verification receipt was written during process cleanup.

## Linux Tkでの元入力によるキー・フォーカス照合

Alpine Linuxの実Tkウィンドウで、本家と同じERB・設定を使い、
3経路に含まれる11件を照合しました。CPython・PyPyの両方で
観測した36行ずつが、本家の選定行と一致しました。キー送信は行わず、
Aが押されていないことと実際のフォーカスをX11から取得しました。

手動で再現する場合は、GETKEYとGETKEYTRIGGEREDの各経路では
表示されたゲームウィンドウをAを解放したまま前面にします。
共有経路では別プロセスのウィンドウを先に前面にし、
`PHASE INITIAL_INACTIVE` 後にゲームを前面へ移します。
`SENTINELS` が表示されたら元のウィンドウにフォーカスを戻します。
各フォルダーの生ログと、ID別に抽出した値を照合できます。

Windows参照GUIでも3経路36行が同じ本家の原票と一致しました。共有経路では、
別プロセスの待機ウィンドウとゲームの間で実際にフォーカスを移し、
`ISACTIVE()` が `0 → 1 → 0` になりました。元のデスクトップへ復帰する前に
ゲームの最終ログを取得し、試験結果JSONは終了処理中に保存しました。
