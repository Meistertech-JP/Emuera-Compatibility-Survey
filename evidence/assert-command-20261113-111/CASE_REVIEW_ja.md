# ASSERTのデバッグ有効時比較（ASSERT01 / ASSERT02）

本家Emuera1824+v24と公開PyEmuera 3.0.0 pyz（SHA-256 `8a7b3697b97155c4dc994c8349c6756bb0401000d3bbccd8e85ff046e3774b35`）を、同一の固定fixtureごとにデバッグ有効で比較した。本家は`-Debug`、PyEmueraは`--debug`、CPython 3.12.10、`python -I`で起動。Py側のsource tree importはなし。本家の入力は隔離デスクトップ上の自動入力`@DEBUG`のみで、ユーザー側のキー入力を使っていない。

## 結果

- **ASSERT 1 (`ASSERT01`)**: Native独立2回のdebug logは原バイトで一致し、`TRACE_BEFORE_ASSERT`の後に`TRACE_AFTER_ASSERT`が記録された。Pyもstderrに両方の印を出し、rc 0。後続へ進む点で`matched_scoped`。
- **ASSERT 0 (`ASSERT02`)**: Native独立2回のlogは一致し、`TRACE_BEFORE_ASSERT`とASSERT 0の診断を記録、`TRACE_AFTER_ASSERT`は記録しなかった。Pyはrc 1、`E_ASSERT: ASSERT failed: 0`を出し、後続印なし。**停止位置・後続非実行は一致するが、診断文言とエラー表現は異なる**ため`different_scoped`。

Native側プローブの終了コードは、debugエラーダイアログを閉じた自動化後の値であり、自然終了コードとして評価しない。判断は繰り返し一致したdebug logとPyの出力・停止位置による。

## ソース根拠

`SOURCE_EXCERPTS.txt`にNativeの`DEBUG_FUNC`登録、非debug時の引数解析・命令実行スキップ、debug時のASSERTゼロ例外、およびPyの`program.debug`分岐を抜粋した。したがって本記録の適用範囲はdebug有効のASSERT 1/0。非debugの実機比較は、起動時タイトル待ちで命令が実行されなかった試行のみであり、判定材料に含めない。副作用式、型境界、エラー位置の他条件は未検証。製品コードの変更なし。
