# SAVELOADDELETE203の実行条件と保存結果 / SAVELOADDELETE203 conditions and saved output

[元の実行条件](conditions.json)には対象スロット3、控えのスロット4、コールバック順、比較した17項目があります。保存と読込は各エンジンで同一プロセス内に行いました。スロット4のファイルはその実行で生成したものです。追試では元のERB・ERH・CSV・設定を使い、これらの生成物を初期スロットに置く必要はありません。

[出典とSHA-256](index.json)で3走の原票を示します。本家2走のスロット4は同じバイト列だったため、ファイルは1点です。PyEmuera 3.0.0のスロット4はJSONです。比較対象は元のログに記録された論理状態であり、保存形式の相互読込はこの試験の対象外です。

The [original conditions](conditions.json) identify slot 3, mirror slot 4, the callback order and the 17 selected state fields. Each engine performed the save and load in one process. The retained slot 4 files are outputs from that run. To replay, use the original ERB, ERH, CSV and configuration with neither generated mirror pre-staged.

The [record and SHA-256 values](index.json) identify all three archived runs. The two Native mirrors are byte-identical and share a single included file. Released PyEmuera 3.0.0 used JSON for its mirror. The original comparison concerns the observed logical state. Cross-loading is outside its scope.
