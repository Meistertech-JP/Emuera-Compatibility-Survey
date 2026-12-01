# 共有実行と配列検索 / Shared launches and array search

共有4入力で81条件、配列検索の61入力で64条件を検証します。PyEmuera 3.0.0と3.1.0.dev1の実行体はハッシュで固定されます。使用した入力、本家の保存履歴、CLIの出力を索引から参照できます。Windows Python 3.12.10で計測したCLIの終了値と出力を照合します。

The shared fixtures cover 81 cases in four launches; the string-array search fixtures cover 64 in 61 launches. The replayers require the recorded PyEmuera binaries and check their hashes. Index entries link the inputs, Native histories and CLI output. The byte comparison uses Windows Python 3.12.10.

```text
python check.py <survey.zip>
python replay_shared.py <survey.zip> <public.pyz> <candidate.pyz> <new-output-directory>
python replay_search.py <survey.zip> --public <public.pyz> --candidate <candidate.pyz>
```
