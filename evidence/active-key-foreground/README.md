# 前面・キー解放時のGETKEY比較 / Foreground key-release comparisons

[観測記録 / Observation index](index.json)

設定とERBを固定し、Windowsの隔離入力デスクトップで本家Emueraと、クラシックコンソールから起動したPyEmuera 3.0.0／3.1.0.dev1を比較しました。2種類のfixtureで、それぞれ範囲外の -1／256 とキー65解放時の返り値・引数評価の副作用・RESULTを観測しました。キーは送信していません。保存した本家ログと今回の3者のログは、fixtureごとに原バイトで一致しました。本家はDONEの保存後に所有プロセスを終了し、PyEmuera両版は終了コード0でした。

再実行時は各fixtureのERBと設定を新しいバリアントフォルダーに配置し、空のCSVフォルダーを作成します。本家exeはこのフォルダーで起動し、前面を維持します。PyEmueraはクラシックコンソールから `python -I -B PyEmuera.pyz --debug .` を同じ入力で実行します。Aキーを解放したままにし、それぞれの出力ログを採取します。通常のデスクトップとの入力混在を避け、隔離環境を使用してください。キー押下中・押下遷移・バックグラウンドの結果はこの比較に含みません。

The same ERB and configuration were run on an isolated Windows input desktop with Native Emuera and, in classic ConsoleHost, PyEmuera 3.0.0 and 3.1.0.dev1. Two fixtures cover out-of-range values -1 and 256 and released key 65. They record the return value, argument side effects, and RESULT. No keys were sent. For each fixture, all three new logs match the saved Native log byte for byte. The owned Native process was closed after DONE was saved. Both PyEmuera versions exited with status 0.

To repeat the comparison, copy the ERB and configuration from the selected case into a clean variant folder with an empty CSV directory. Start Native Emuera in that folder and keep it in the foreground. For each PyEmuera version, run `python -I -B PyEmuera.pyz --debug .` from classic ConsoleHost with the same input. Leave the A key released and collect the output logs. Use an isolated environment to avoid mixing input. Key-down, key transitions, and background behavior are outside this observation.

### 実行原票 / Original run receipts

- [GETKEY](receipts/GETKEY.json)
- [GETKEYTRIGGERED](receipts/GETKEYTRIGGERED.json)

原票は保存時の原バイトです。比較票に記録されたSHA-256と一致し、入力・実行体・終了状態・観測マーカーを各実行に結び付けます。本家側の前面状態の根拠はERBの `ISACTIVE=1` です。CLI側には前面コンソールでのキー状態のサンプルもあります。3者の出力は同一バイトなので、ログは共通の1ファイルを参照します。

The receipts retain their original bytes. Their pinned SHA-256 links input files, engine builds, process outcomes and markers to each run. Native foreground evidence is the ERB's `ISACTIVE=1` marker. The CLI receipts also retain foreground-console key-state samples. Each group uses one shared log because the archived logs from all three engines were byte-identical.

```sh
python -I -B evidence/active-key-foreground/check_stored.py
```
