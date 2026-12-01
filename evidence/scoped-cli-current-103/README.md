# 固定入力のCLI再照合 103件 / CLI replay of 103 fixed-input cases

調査候補v81の実行条件から、公開PyEmuera 3.0.0と現行3.1.0.dev1をWindowsで再実行しました。固定入力と本家の保存ログは、各ケースの元の比較票から参照できます。本家側の観測は保存ログを使用しています。

公開3.0.0の出力・終了コードは、過去に保存したCLI出力と103件すべて一致しました。現行候補は99件で旧開発候補の出力・終了コードと一致しました。残るGCREATE・GCREATEDの命令形／式形4件は、現行候補が本家の保存ログと同じ戻り値を返し、後続のDONEに到達しました。この4件の比較対象は戻り値と処理の続行です。

On Windows, we reran public PyEmuera 3.0.0 and the current 3.1.0.dev1 build using the fixed inputs and launch conditions in survey revision v81. The case pointers identify the original comparisons, inputs, and archived native observations.

The public build reproduced its archived output and exit code for all 103 cases. The current build reproduced the earlier development build in 99 cases. In the four GCREATE/GCREATED command and expression cases, the current build produced the same return values as the archived native runs and reached DONE. This comparison covers return values and continuation for those four cases.

```text
python -B -X utf8 replay.py SURVEY_V81_ZIP PUBLIC_PYZ CURRENT_PYZ NEW_RUN_DIRECTORY
python -B -X utf8 verify.py SURVEY_V81_ZIP run NEW_VERIFICATION_JSON
```

Windowsで再実行する場合は、スクリプトが検査するSHA-256と一致するZIP・pyzを指定してください。同梱の run ディレクトリを使う場合は、再実行をせず2行目だけで照合できます。

Use the pinned ZIP and engine builds when rerunning under Windows. The second command alone checks the provided run directory against the survey.

## 停止前の引数評価 / Argument evaluation before a stop

現行の調査ZIPと同梱の保存結果を使う場合は、次のコマンドを実行します。
検証器はBAR／HTML系の停止ケースで、ERBのマーカー定義を確認し、本家と両PyEmueraの
引数評価回数・順序を比較します。停止後の変数や処理の続行はこの比較の範囲外です。

Use the current survey ZIP with its stored run directory. For BAR and HTML cases that stop,
the verifier ties the markers to the ERB and compares argument-evaluation counts and order
across Native and both PyEmuera builds. The scope ends at the recorded stop.

```text
python -I -B -X utf8 evidence/scoped-cli-current-103/check_stored.py SURVEY_ZIP evidence/scoped-cli-current-103/run NEW_VERIFICATION_JSON
```
