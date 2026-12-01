# CASE289 非左辺デクリメントの停止後観測

後続の `CASE289_DEC_NONLVALUE_NEW_EXACT` は、元と同じ入力で19行目のWAITを解除し、20行目の `C=--(A+1)` での停止と、停止後の5変数を確認しました。本家は隔離デスクトップ上で2回起動し、停止ごとにデバッガーで2回読み取りました。本家のプロセスは採取後にハーネスが終了しました。PyEmuera 2版では停止したVMの変数を読み取りました。

元の `CASE289_ABORT_DEC_NONLVALUE_RAW_TEXT_SERIALIZATION` はWAIT解除前で途切れており、判定は `blocked` のままです。停止後にERBで出力する行と最後のOUTPUTLOGは後続観測でも未到達です。

展開先のルートから保存済みのfixture・ログ・比較を照合できます。

```text
python -I -B evidence/dec-nonlvalue-exact-followup/replay.py
```

Windowsで本家を再実行する場合は、固定のEmuera1824+v24のexe、共有ロックのディレクトリ、新規出力先を指定します。GUI入力は隔離デスクトップ上で行います。`--public` または `--candidate` を指定すると、ハッシュを検査した対応版のPyEmueraでVM観測も再実行できます。`--candidate` は保存観測と同一の `806a53a8…` を受け付けます。

```text
python -I -B evidence/dec-nonlvalue-exact-followup/replay.py --native EMUERA.exe --lock-dir SHARED_LOCK --out NEW_NATIVE_OUTPUT
python -I -B evidence/dec-nonlvalue-exact-followup/replay.py --public PYEMUERA_3_0_0.pyz --out NEW_PYEMUERA_OUTPUT
```
