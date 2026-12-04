# OPCONT268 successor readback

The OPCONT262 observer stopped before these conditions could all run. The later OPCONT268 fixture
corrected seven uses of `STRLENU` to `STRLENSU` in the observation code. The retained OPCONT268
Emuera logs agree byte for byte. The default replay compares the same input and the selected values,
helper call order, and completion markers with those logs.

Windows and Linux each ran the shared Native-bound condition once. Both output logs match the
Native log byte for byte, including the cases for `>=` and `<=` that differed in the historical
OPCONT268 comparison. Their findings are attached to the original OPCONT268 cases. Each scenario
also has a separate replay condition with no bound Native evidence. Case-level aggregation still
reports unverified when that additional condition is included. The recorded OPCONT262 and OPCONT268
historical verdicts remain in the case register.

[Case-by-case receipt](receipt.json)

## 後続OPCONT268の照合

OPCONT262の観測用コードは途中で停止しました。後続OPCONT268は、観測用コードの7か所で
`STRLENU` を `STRLENSU` に変更しています。同じ後続入力で再生し、値、補助関数の評価順、
完了行を保存済みの本家ログと照合しました。

本家原票と条件が一致するバッチをWindowsとLinuxで各1回実行し、両OSのログ全体が本家と原バイトで
一致しました。過去のOPCONT268で差があった `>=` と `<=` も、同じ範囲で一致しています。
各シナリオには本家原票が結び付いていない別条件もあり、その条件を含めたシナリオ全体の再生判定は
未確認です。OPCONT262とOPCONT268の当初の判定は台帳に残しています。

[ケース別の照合記録](receipt.json)
