# INRANGECARRAYのキャラクタ範囲比較

[English](README.md)

REQ1739（式形式）とREQ2514（命令形式）について、Windowsで4キャラのCFLAGを `[1,2,1,0]` に設定し、同じ入力をEmuera1824+v24、PyEmuera 3.0.0、3.1.0.dev1で比較しました。各形式で4条件、計24実行です。値の上下限の引数には1と2を指定しました。

| 添字範囲 | Emuera1824+v24 | PyEmuera 3.0.0 | PyEmuera 3.1.0.dev1 |
| --- | --- | --- | --- |
| 空 `[2,2)` | 0・継続 | 0・継続 | 0・継続 |
| 逆転 `[3,1)` | 0・継続 | 14行目で停止 | 0・継続 |
| 負の開始 `[-1,4)` | 14行目で停止 | 14行目で停止 | 14行目で停止 |
| 末尾超過 `[0,5)` | 14行目で停止 | 14行目で停止 | 14行目で停止 |

継続したケースでは、式形式はRESULTの777を保持し、命令形式はRESULTに0を書き込みました。RESULTSの番兵値は両形式で保持されました。停止位置は診断から確認しました。停止後の状態と本家の自然終了は観測範囲外です。本家は隔離デスクトップで起動し、キーを送らず、ログ取得後に実行ハーネスが終了しました。過去のケース判定は保持しています。

親ディレクトリの実行器で保存結果をオフライン照合できます。

```text
python -I -B replay-inrangecarray-size4.py inrangecarray-size4-replay-02 --verify
```

Windowsで再実行する場合は、新しい出力先と、同じSHAの調査ZIP、本家配布ZIP、公開版pyz、開発候補pyz、同じPC上の比較者が共有するロックフォルダーを指定します。

```text
python -I -B replay-inrangecarray-size4.py NEW_OUTPUT --survey SURVEY_ZIP --native-archive NATIVE_ZIP --public PUBLIC_PYZ --candidate CANDIDATE_PYZ --lock-dir LOCK_DIR
```

[実行体のSHA・ケース別結果](readback.json)
