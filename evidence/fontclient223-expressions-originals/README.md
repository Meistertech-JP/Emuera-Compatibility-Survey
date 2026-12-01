# FONTCLIENT223 の描画領域 / FONTCLIENT223 drawing area

[当時の証拠 / Historical evidence](index.json) · [本家の再実行原票 / Native replay receipt](native-geometry.zip)

当時の本家ログでは幅760・高さ461を観測しました。公開PyEmuera 3.0.0はクラシックコンソールを利用できない条件で `E_PLATFORM` となり、元の2ケースの判定は `blocked` です。

元と同じERB・設定で本家を再実行し、元の本家ログと原バイト一致を確認しました。完了マーカーを保存した時点で、Win32で取得した描画コントロールは760×461、フォーム全体のクライアント領域は778×504でした。高さ専用のERBが返すのは高さだけです。両ケースとも本家は採取後に検証側が終了し、自然終了は未観測です。

別の同一fixture追試では、公開3.0.0と当時の開発版が表示可能なクラシックコンソールで完了し、各クエリの結果がWin32で測定した自分の領域640×450と一致しました。観測値は各ホストに依存します。[クラシックコンソールの比較記録](../paired-launch-replays-20261127/index.json)

The original Native logs report width 760 and height 461. Public PyEmuera 3.0.0 reported `E_PLATFORM` without a usable classic console. The original two case verdicts remain `blocked`.

The Native replay used the original ERB and configuration and reproduced the archived history byte for byte. At the completion marker, independent Win32 measurements found a 760×461 drawing control in a 778×504 form client area. The height-only ERB does not query width. The harness closed the owned process after capture. Natural exit was unobserved.

In a separate replay on the same fixture, public 3.0.0 and the contemporary development build completed with a visible classic console and reported values matching their own 640×450 Win32 client area. Results depend on the host. [Classic console comparison record](../paired-launch-replays-20261127/index.json)

Windowsで展開先のルートから実行します。既存の共有ロック用ディレクトリと新規出力先を指定します。 / Run from the extracted package on Windows with the shared lock directory and a new receipt path.

```text
python -I -B evidence/fontclient223-expressions-originals/replay_native_geometry.py LOCK_DIRECTORY NEW-RECEIPT.zip
```
