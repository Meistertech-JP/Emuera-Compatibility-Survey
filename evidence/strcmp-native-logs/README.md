# 文字列比較4件の本家出力ログ / Native output logs for four string comparisons

[ケース別索引 / Case index](index.json)

STRCMP02–05の本家実行は画面で保存されていました。文字列比較結果の直後、`PRINTL DONE` と `INPUT` の間に `OUTPUTLOG` を1行加え、同じ設定で本家・公開3.0.0・現行3.1.0.dev1を実行しました。4件とも、本家の新しいログは保存画面の観測値と一致し、現行版も同じ値を出しました。公開3.0.0では過去と同じ差を再現しました。

The earlier STRCMP02–05 Native observations were saved as screen captures. The derived ERB adds one `OUTPUTLOG` between `PRINTL DONE` and `INPUT`, after the comparison results have been printed. With the same configuration, all four Native logs match the archived screen observations. The current PyEmuera build matches those values, and PyEmuera 3.0.0 reproduces the historical differences.

再実行時は対象ケースの派生ERBと設定を新しいフォルダーに置き、`ERB` と空の `CSV` を用意します。索引のハッシュに一致する本家exeを隔離環境で起動し、待機に入るまでの `emuera.log` を取得してください。CLI側は同じ入力で `python -I -B ENGINE.pyz .` を実行し、標準入力に `0` と改行を渡します。本家ログは入力待ちより前の観測のみです。本家の自然終了は測定していません。

To rerun, put the case-specific derived ERB and configuration in a clean folder with `ERB` and an empty `CSV` directory. Run the pinned Native executable in an isolated environment and read `emuera.log` before releasing the wait. Run each pinned CLI build with `python -I -B ENGINE.pyz .` and send `0` followed by a newline to stdin. The Native log covers observations before the wait. Natural exit was outside the scope of the Native run.

```text
python -I -B evidence/strcmp-native-logs/check_stored.py SURVEY_ZIP
```
