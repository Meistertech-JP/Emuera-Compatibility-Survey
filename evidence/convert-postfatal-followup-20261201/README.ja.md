# 不正な基数で停止した直後のCONVERTの状態

[English](README.md)

`CONVERT_EXPLORATORY_OUTPUTLOG_GATE_20261116` の後続観測です。元試行の判定は `blocked` のままです。[修正済みfixture](../paired-launch-replays-20261127/verified-followups/CONVERT_EXPLORATORY_OUTPUTLOG_GATE_20261116/ERB/SLICE_RADIX.ERB) にエラー前のマーカーと `WAIT` 1回を加えました。入力はEnter 1回で、3版とも11行目で停止しました。本家はWindowsの隔離デスクトップ上でデバッガーから2度読み戻し、PyEmueraは実行時エラー捕捉直後のVMから読み出しました。

| Engine | A:0 | B:0 | RESULT:0 | RESULTS:0 |
|---|---:|---:|---:|---|
| Emuera1824+v24 | 1 | 2 | 777 | SENTINEL |
| PyEmuera 3.0.0 | 2 | 12 | 777 | SENTINEL |
| PyEmuera 3.1.0.dev1 (7163b50d) | 1 | 2 | 777 | SENTINEL |

[比較結果とファイルSHA](readback.json)・[fixture](native/game/ERB/SLICE_RADIX.ERB)・[本家の照会1](native/debugger-query-1.txt)・[本家の照会2](native/debugger-query-2.txt)・[3.0.0の記録](public/result.json)・[3.1.0の記録](candidate/result.json)

本家の取得とランチャーの復帰は成立しました。呼び出し元が結果の階層を誤って参照し、結果JSONを保存できなかったため、保存されたデバッガー出力2本を読み戻して確認しました。本家の自然終了は観測範囲外です。再実行には当該版のエンジンを指定してください。再実行器がSHA-256を検証し、本家には既存のWindowsハーネスを使用します。

```text
python -B evidence/convert-postfatal-followup-20261201/replay.py public <3.0.0.pyz> <new-output-directory>
python -B evidence/convert-postfatal-followup-20261201/replay.py candidate <3.1.0.dev1.pyz> <new-output-directory>
python -B evidence/convert-postfatal-followup-20261201/replay.py native <Emuera1824+v24.exe> <new-output-directory> --lock-dir <existing-shared-lock-directory>
```
