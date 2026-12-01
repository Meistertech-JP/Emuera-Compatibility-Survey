# キャラデータ照会の命令登録

[English](README.md)

CHARQUERY226の11条件では、本家がCHKCHARADATA（5条件）とFIND_CHARADATA（6条件）を命令として実行しました。公開PyEmuera 3.0.0の元試行では、厳格設定のもと最初のCHKCHARADATA（20行目）で読み込みが止まり、照会後の値は未観測です。

保存した11行を固定pyzの字句解析と命令・構文レジストリに照会しました。公開3.0.0では両命令名が未登録で、同じ設定なら引数やデータの内容にかかわらず、実行前に拒否されます。3.1.0.dev1の固定候補では両命令が登録されています。式として呼ぶ場合は別の登録経路です。

FIND_CHARADATAの単独追試では、命令を10行目で拒否しました。これを通常の代入に替えた対照は完了しました。元の設定は共通です。元試行の判定と本家の観測結果は[元照合票](../charquery226-01-original-historical/index.json)を参照してください。

[11行と証拠のSHA](readback.json)・[単独ERB](probe/PROBE.ERB)・[対照ERB](control/PROBE.ERB)

再実行では、空の作業フォルダーに `ERB` フォルダーを作り、単独ERBまたは対照ERBを `ERB/PROBE.ERB` にコピーします。[共通設定](../charquery226-01-original-historical/shared/inputs/emuera.config) を `emuera.config` のまま置き、`python -I -B <3.0.0.pyz> <作業フォルダー>` を実行します。使用するpyzのSHA-256は比較票に記載しています。別フォルダーで対照を実行してください。
