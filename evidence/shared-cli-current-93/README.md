# 93件のケース別観測と共有14走

本家の観測値は保存ログまたはケース比較票から取り出しました。公開PyEmuera 3.0.0と現行3.1.0.dev1は、固定入力を使ってWindowsで再実行しました。93件は14回の共有実行に含まれます。ケース画面のマーカーと、参照先のバッチ全体のログを併せて確認できます。

# 93 case observations and 14 shared replays

Native observations come from archived logs or case records. We reran public PyEmuera 3.0.0 and the current 3.1.0.dev1 candidate on Windows with fixed inputs. The 93 cases share 14 launches. Case pages show selected observations and link to full batch streams.

展開したディレクトリのルートから、保存結果を再照合できます。 From the root of an extracted survey ZIP, run the following command to verify the stored results.

```text
python -I -B evidence/shared-cli-current-93/check_stored.py SURVEY_ZIP evidence/shared-cli-current-93/run NEW_RESULT_JSON
```

## 公開ZIPからの再実行

WindowsでPython 3.12.10を使用し、展開した候補にある次のスクリプトを実行します。元の調査フォルダーは不要です。引数には候補ZIP、公開3.0.0のpyz、検証対象の3.1.0.dev1のpyzを渡してください。候補のpyzは検証済みのSHA-256をスクリプトで照合します。

    python -I -B evidence/shared-cli-current-93/replay_from_survey.py SURVEY_ZIP PUBLIC_PYZ CANDIDATE_PYZ

1ケースだけを確認する場合は末尾に次を付けます。同じ共有走の出力が複数ケースに対応します。

    --case FIND_ELEMENT_STRING_PARENT_20261116_R0_BAD_EMPTY_0

この手順は両CLI版の標準出力・標準エラー・終了コードを保存値と比較します。本家の出力は既存の観測記録を参照できます。

## Replay from the survey ZIP

On Windows with Python 3.12.10, run this script from the extracted candidate. Pass the survey ZIP, the public PyEmuera 3.0.0 pyz and the tested 3.1.0.dev1 pyz. The script verifies the engine SHA-256 pins. The original development directory is unnecessary.

    python -I -B evidence/shared-cli-current-93/replay_from_survey.py SURVEY_ZIP PUBLIC_PYZ CANDIDATE_PYZ

To select a case, append the following option. Several cases may share the same launch and streams.

    --case FIND_ELEMENT_STRING_PARENT_20261116_R0_BAD_EMPTY_0

The procedure compares stdout, stderr and the exit code of both CLI versions against the stored results. The existing Native observations are linked in the case pages.

## キャラクター配列の再実行 / Replaying the character-array comparison

CMATCH・INRANGECARRAYの要件カードが表示する開発版の保存結果は、SHA-256
`806a53a8ef6fccc469e13b481e044e48c2ad1e79a003ced07a7fd42d92aa469b`
のpyzで採取しました。以下のコマンドは共有入力を再実行して、両PyEmueraのstdout・stderr・終了値を照合します。
本家の結果は保存ログです。同じ共有実行に式形式と命令形式の両方が含まれます。

The development results shown on the CMATCH and INRANGECARRAY requirement cards were recorded with the
SHA-256 pinned build above. The command compares both PyEmuera versions' streams and exit status
using the shared input. The same launch covers expression and statement forms. Native results are archived.

~~~text
python -I -B evidence/shared-cli-current-93/replay_from_survey.py SURVEY_ZIP PUBLIC_PYZ PYZ_806A --case CHARARRAYINVOKE_CMATCHCMD --case CHARARRAYINVOKE_INRANGECARRAYCMD
~~~

凍結原票から本家2走と公開3.0.0の元入力・設定・ログを照合し、同じ入力で最終候補
`f034f173…` の24マーカーを確認しました。本家ログと最終候補のログは原バイトで一致しています。
[実行条件・証拠のSHA-256](../chara-array-invocation-161/invocation-readback.json) を参照してください。
公開3.0.0の元起動票でハッシュが記録されていない項目は、同じ実行フォルダーの保存物を照合しています。
上のコマンドの `PYZ_806A` に最終候補を指定した場合、検証器が対応するのはキャラクター配列の4ケースです。

The original inputs, configuration and logs were checked against the frozen evidence for both
Native runs and public 3.0.0. Using those inputs, all 24 markers were checked in the final build
`f034f173…`. Its log is byte-identical to the Native log. See the
[launch conditions and file hashes](../chara-array-invocation-161/invocation-readback.json).
The original public launch record omits engine and input hashes. The inputs were checked against
the files preserved alongside that record. When passing the final build in place of `PYZ_806A`,
the script supports only the four character-array cases.
