# Display and training, CSV and Unicode replays / 表示・育成・CSV・Unicodeの再実行

The five display and training fixtures cover 100 recorded cases. Current CLI streams and exits match the public replay. For 82 cases, the retained current text history matches both archived Native histories byte for byte. The other 18 refer to one ADDSPCHARA fixture, whose Native log matches after the documented wrap in marker O14 is joined. The console history comparison does not cover visual styling.

表示と育成の5入力は、保存された100ケースを含みます。現行CLIの標準出力・標準エラー・終了値は公開版の再実行と一致しました。82件は現行候補の表示履歴が本家2本の原バイトと一致。残る18件は同じADDSPCHARA入力の結果で、O14の折り返し1か所を連結すると表示履歴が一致しました。観測範囲は表示履歴です。

The 96 CSV, slice and Unicode conditions share 81 launch fixtures. Public 3.0.0 reproduces every archived stdout and recorded exit. Current 3.1.0 matches the observed case markers and stop locations within the saved comparison scopes. The Unicode results retain six direct rendering differences and the two known empty-UNICODEBYTE diagnostic differences. Those comparisons keep the original engine's raw output and preserve the historical verdicts.

CSV・文字列切り出し・Unicodeの96条件は81起動で観測します。公開3.0.0は全起動で保存stdoutと終了値を再現しました。現行候補は保存観測の範囲でマーカーと停止行が一致しました。Unicodeの直接表示6件と空文字でのUNICODEBYTEの診断2件は差が残っています。比較資料には元の出力と歴史判定を保持しています。

## Windows replay / Windowsで再実行

Use the engine SHA-256 values pinned in the replay scripts. Run each verifier against the new output directory produced by its replay.

再実行スクリプトに記載したエンジンのSHA-256を使用してください。各照合スクリプトには、対応する再実行が作成した出力ディレクトリーを指定します。

    python -I -B evidence/display-data-and-training-current/replay.py SURVEY_ZIP PYEMUERA_3_0_PYZ CANDIDATE_PYZ NEW_DISPLAY_OUTPUT
    python -I -B evidence/display-data-and-training-current/verify_scoped.py SURVEY_ZIP NEW_DISPLAY_OUTPUT
    python -I -B evidence/csv-slice-and-unicode-current/replay.py SURVEY_ZIP PYEMUERA_3_0_PYZ CANDIDATE_PYZ NEW_CSV_OUTPUT
    python -I -B evidence/csv-slice-and-unicode-current/verify_scoped.py SURVEY_ZIP NEW_CSV_OUTPUT
