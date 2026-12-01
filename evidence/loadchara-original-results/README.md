# LOADCHARA original conditions / LOADCHARAの原条件と実行結果

The five recorded conditions are corrupt character data, game identity mismatch, version mismatch, filename handling, and helper result order. The original Native Emuera and PyEmuera 3.0.0 logs are linked alongside the exact input files for both save layouts. The development candidate ran all ten input layouts. In the eight non-corrupt runs, its internal log matched both archived logs byte for byte. With corrupt data, the candidate stopped on line 7 with the file-format diagnostic, as the saved Native observation did. The archived 3.0.0 run continued to the next marker.

原条件はキャラクターデータの破損、ゲーム識別子不一致、バージョン不一致、ファイル名処理、ヘルパーの結果順の5つです。本家Emueraと公開3.0.0の保存ログに、両形式で実際に使用した入力ファイルをリンクしています。開発候補は5条件を各形式で実行しました。破損以外の8走では、内部ログが両エンジンの保存ログと原バイトで一致しました。破損データでは本家原票と同じ7行目で形式エラーにより停止し、公開3.0.0の原票では次のマーカーまで進みました。

The historical verdict is preserved. The new process runs are for the development candidate. / 歴史判定を維持し、今回の追加実行は開発候補の結果として記録しています。

To verify the linked assets / 参照した証拠ファイルの検査

    python evidence/loadchara-original-results/check.py <survey.zip>

## Windows CLI replay / WindowsでCLIを再実行

    python -I -B evidence/loadchara-original-results/replay_from_public_zip.py SURVEY_ZIP CANDIDATE_PYZ NEW_OUTPUT_DIRECTORY

The runner reconstructs the ten archived input layouts and compares the recorded stdout, stderr, any emitted internal log and the exit value.

保存済みの入力10配置を展開し、stdout、stderr、生成された内部ログと終了値を照合します。
