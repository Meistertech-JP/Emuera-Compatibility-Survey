# 最終候補での演算子5条件と実時計P37の再観測

PyEmuera 3.2.0の同じ実行物（SHA-256 `ddd26405d09404313fde42609b26e1d9477763cd5b41e73a6a7be99aa7cd93ea`）を、WindowsとAlpine LinuxのCPython・PyPyで実行しました。4環境すべてで、次の6条件の診断と観測値が本家Emuera 1.824+v24の保存ログに基づく期待値と一致しました。

- 演算子5件では、観測式を修正して未呼出関数を呼び出す既存の派生ERBを使用しました。呼出前の変数とマーカー、23行目の診断と理由、呼出後のマーカーに到達しないことを確認しました。[派生ERBと本家ログ](../README.md)
- P37では、`GETTIME` の結果を `OUTPUTLOG` で保存する既存の派生ERBを使用しました。`RESULT:0` の17桁の時刻と `RESULTS:0` の秒単位の文字列がそれぞれの走行の開始・終了時刻に収まり、隣接欄も本家と一致しました。[本家の取得区間と期待値](../../review05-live-clock-intervals/P37/native-01.json)

| 環境 / Environment | 観測値 / Observations | 生出力 / Raw streams |
| --- | --- | --- |
| Windows CPython | [JSON](windows-cpython.json) | [ZIP](windows-cpython.zip) |
| Windows PyPy | [JSON](windows-pypy.json) | [ZIP](windows-pypy.zip) |
| Alpine Linux CPython | [JSON](linux-cpython.json) | [ZIP](linux-cpython.zip) |
| Alpine Linux PyPy | [JSON](linux-pypy.json) | [ZIP](linux-pypy.zip) |

各JSONには入力ファイル・本家ログ・候補の出力のSHA-256、終了コード、観測値を収録しています。ZIPには同じJSONと各ケースの標準出力・標準エラー、P37のUTF-16ログがあります。Surveyのルートから次のコマンドを実行できます。出力先には新しいファイル名を指定します。

```console
python -B evidence/review05-reached-operators-and-classic/final-b786d4dd/replay.py evidence /path/to/PyEmuera.pyz /path/to/new-result.zip
```

## Final-engine replay of five called operators and the P37 clock

All six derived fixtures matched the saved Emuera 1.824+v24 observations on Windows and Alpine Linux under both CPython and PyPy, using the PyEmuera archive identified above. The five operator fixtures explicitly call a previously uncalled function. The comparison checks the pre-call markers and values, the diagnostic at line 23, its reason, and the absence of the post-call marker. P37 adds an output-log instruction. Each run checks the time in the numeric and string result slots against its own measured local interval, together with adjacent slots. The original cases retain their original inputs and verdicts.

The table links each run to a machine-readable observation and a ZIP with its raw streams. Run the command above from the Survey root with a new output filename. Use the desired interpreter for both the replay and its child process.
