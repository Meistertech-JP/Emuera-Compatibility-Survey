# TINPUTDEFAULTSIDEFX01 の本家計時追補

[English](README.md)

再生条件キー `42dfe37630633a395d4c4bb8dbc2d05688cec8e92224a97fa706b2c830688c69` の [元の ERB](../../../csv-decl-tinput-historical/TINPUTDEFAULTSIDEFX01/TINPUTDEFAULTSIDEFX01.ERB) と [設定](../../../csv-decl-tinput-historical/TINPUTDEFAULTSIDEFX01/native-run01/emuera.config) を使用した。ERB は `TINPUT` に10,000 msを指定する。既存の動作判定は `matched_scoped`。追補では本家1回分の実行と計時を記録し、計時の一致判定は設けていない。 [互換性台帳](../../../../compatibility/records.jsonl) · [既存の選定観測](../../batch-summary.json)

| 原票 | 選定した動作 | 計時 |
| --- | --- | --- |
| [本家 Windows 再観測](observation.json) | `TIMEOUT_SENTINEL`、`RESULT=41`、`RESULT:1=42`、続行マーカー。既定式は41を返し、`RESULT:1` を一度だけ増加させた。 | プロセス生成直後に観測を開始。10,468.954 msではログ未取得、10,490.059 msでタイムアウト後の完全な `OUTPUTLOG` を取得。 |
| [保存済み PyEmuera Windows 観測](../windows.json) | 同じタイムアウト分岐・既定式の副作用・続行を、次の入力待ちで採取。 | ホストが `input.requested` を受信してから、同じ入力 ID の `input.expired` を受信するまで10,000 ms。 |
| [保存済み PyEmuera Alpine Linux 観測](../linux.json) | 同じタイムアウト分岐・既定式の副作用・続行を、次の入力待ちで採取。 | ホストが `input.requested` を受信してから、同じ入力 ID の `input.expired` を受信するまで10,002 ms。 |

[本家の新規ログ](native-outputlog.bin) と、保存済みの [本家1回目](../../../csv-decl-tinput-historical/TINPUTDEFAULTSIDEFX01/native-run01/emuera.log)・[2回目](../../../csv-decl-tinput-historical/TINPUTDEFAULTSIDEFX01/native-run02/emuera.log) のログは、いずれも SHA-256 `99c77f23803a06247ce8ac6745c80cdaf1975f6f999c23d2e5ee0deb0d8d1e30`。固定した本家実行ファイルの SHA-256 は `14cf28c137c6b76396c4d02fcb23ba6a31132301ce1fe0fcbab8c9f1c29d8964`。保存済みの本家2回分は動作の原票で、実測時間の記録はない。本家と PyEmuera は採取の起終点が異なるため、タイマー精度の一致は推定しない。

## 本家観測の再現

Windows の完全な Git クローンで、Survey のルートから [隔離観測スクリプト](observe_native.py) を実行する。出力先はチェックアウトの外にある未作成のディレクトリを指定する。

```powershell
python -I -B -X utf8 evidence/review05-print-save-timeout/TINPUTDEFAULTSIDEFX01/native-timing/observe_native.py --out ../tinput-default-sidefx01-observation
```

スクリプトは共有 Native ロックを取得し、固定実行ファイルを専用デスクトップで1回起動する。キー送信・デスクトップ切替なしでログを取得し、後続の `INPUT` で待つ所有プロセスを終了する。起動せずに元の入力とログを確認するには、`--out` の代わりに `--verify-only` を指定する。
