# DEBUG218 の実GUI照合 / DEBUG218 in the actual GUI

[原ERB / Original ERB](../gui-buffer-originals-20261113-14/debugoutput218-debugclear/fixture/ERB/DEBUG218.ERB) · [本家の開発者出力 / Native debug log](../gui-buffer-originals-20261113-14/debugoutput218-debugclear/native-debug.log) · [本家の通常ログ / Native game log](../gui-buffer-originals-20261113-14/debugoutput218-debugclear/native.log)

元のERBとデバッグ設定を用い、WindowsのTkとAlpine LinuxのTk/X11で開発者コンソールを実際に表示して内容を取得しました。DEBUGCLEAR後の2行、式評価回数を表すSTATE0〜4、完了印が本家Emuera 1.824+v24の保存観測と一致しました。通常ログは各実行とも本家と原バイト一致しました。消去前のコンソール本文は、この経路では取得していません。

The original ERB and debug configuration ran in mapped Tk debugger windows on Windows and Alpine Linux. The two visible lines after DEBUGCLEAR, the evaluation counts in STATE0–4, and the completion marker matched the saved Emuera 1.824+v24 results. Each game log was byte-identical to the Native log. The console text before DEBUGCLEAR was outside this observation.

- [保存本家の観測 / Retained Native observation](native.json)
- [Windows CPython](windows.json)
- [Alpine Linux CPython](linux-cpython.json)
- [Alpine Linux PyPy](linux-pypy.json)
