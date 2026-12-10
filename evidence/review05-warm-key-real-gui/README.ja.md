# 長押し中のキー状態の実GUI比較

[English](README.md)

凍結222件のうち、実GUIでの長押し確認が残っていた `KEY_RUNTIME10_WARM_GETKEY_EXPRESSION` と `KEY_RUNTIME10_WARM_GETKEYTRIGGERED_EXPRESSION` を追試しました。本家Emuera 1.824+v24の保存ログ2本は原バイトで一致します。本家と同じERB・設定を使い、WindowsとAlpine Linuxの検証用TkウィンドウにShift+Aの押下・解放を送りました。[元のfixtureと本家ログ](../role-and-key-archived-observations/warm-key/) · [凍結222件の先行判定](../version-comparison-3.2.0/review-05-03f8e194/m3-case-review.jsonl)

| 観測 | 本家 | PyEmueraの各ビルド4走行 |
| --- | --- | --- |
| 前面化前の `ISACTIVE()` | 0 | 0 |
| 安定した押下中の4回の戻り値 | `1,0,1,0` | `1,0,1,0` |
| 安定した解放後の4回の戻り値 | `0,0,0,0` | `0,0,0,0` |
| 引数の評価回数 | 各ブロック4回 | 各ブロック4回 |
| `ONEINPUTS` と `RESULT:0`・`RESULT:1` | `A`, `701`, `861116` | `A`, `701`, `861116` |

押下中の採取回数は本家で19回です。PyEmuera `1855d82e` ではWindowsで16・20回、Linuxで5・4回、後続の `b786d4dd` ではWindowsで17・19回、Linuxで5・4回でした。押下時間に依存する回数は表の比較範囲から外しています。[先行走行](summary.json) · [後続走行](final-b786d4dd/comparison.json)

Linuxの読み取りごとのキー状態を確認すると、途中で解放されたブロックは3つあります。先行ビルドのPyPyでは1回目の直後に解放され、`1,0,0,0` が返りました。両ビルドのCPythonでは3回目の直後に解放され、押下中と同じ `1,0,1,0` が返りました。本家の保存ログでは解放がブロック間に入っています。[読み取りごとの照合と出典](queue-observation.json)

本家のコードはWindowsの `GetKeyState` を呼びます。このAPIが返す状態は、呼び出しスレッドがキーのメッセージをキューから読み取ると更新されます。元のERBでは4回の評価が連続し、メッセージを処理する `AWAIT` はブロック間にあります。途中解放の比較は未確認とし、固定222件の判定には安定した押下・解放時に観測した一致を記録しています。[GetKeyStateの仕様](https://learn.microsoft.com/en-us/windows/win32/api/winuser/nf-winuser-getkeystate) · [固定222件の判定](../version-comparison-3.2.0/review-05-03f8e194/m3-case-review.jsonl)
