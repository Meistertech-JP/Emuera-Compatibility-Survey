# 実行条件と後続検証 / Run conditions and follow-up verification

## 日本語

- PRINTVWは、本家の保存画面と両CLI版の原ログを照合しました。空の入力欄でEnterを押した条件で継続を確認しました。EOFはCLIのみの対照です。
- SAVEVARとLOADVARは、本家v24と現行CLIで同じ行に停止しました。v24の実装はファイル操作前に未実装例外を返します。停止後の永続化を観測した記録はありません。
- 集計配列20件は、当時使用した本家設定のハッシュと、公開3.0.0の保存ディレクトリのファイル集合を照合しました。後続CLI再生では本家と同じ設定ファイルを明示的に配置し、公開3.0.0の保存出力を再現しました。

## English

- For PRINTVW, the saved Native captures and both CLI streams show continuation after empty Enter. EOF is a separate CLI control.
- For SAVEVAR and LOADVAR, Native v24 and the current CLI stop on the same source line. The v24 implementation raises an unsupported-feature exception before file I/O. Subsequent persistence was not observed.
- For the 20 array aggregate cases, the archived Native launch receipts pin the configuration and the preserved public 3.0.0 run directories contain no configuration file. Later CLI replays staged the Native configuration explicitly and reproduced the saved public 3.0.0 output bytes.

保存証拠の検証 / Verify the archived evidence

```text
python -I -B evidence/original-run-conditions/check_stored.py SURVEY_ZIP
```

