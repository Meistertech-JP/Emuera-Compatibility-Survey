# 保存観測149件の再照合

87の共有実行について、保存済みの本家と公開PyEmuera 3.0.0の履歴と診断を再照合しました。69件は対象条件の履歴を両側で区切り、52件は選択した観測が一致、17件は履歴に差がありました。80件は公開3.0.0で対象命令の解釈または関数の解決で停止しました。本家の入力ハッシュが記録されていない6件と、ホスト間で入力ファイル集合が異なる2件は個別に表示します。

# Archived comparisons for 149 cases

We checked the archived Native and public PyEmuera 3.0.0 histories and diagnostics for 87 shared runs. Of 69 cases with selected observations from both hosts, 52 matched and 17 differed. In 80 cases, the public build stopped while parsing a command or resolving a function. The case records identify six cases with unpinned Native inputs and two cases with different input file sets between hosts.

ZIPを展開したルートで実行します。 From the extracted survey directory:

```text
python -I -B evidence/historical-shared-149/check_stored.py SURVEY_ZIP evidence/historical-shared-149/inventory.json NEW_RESULT_JSON
```
