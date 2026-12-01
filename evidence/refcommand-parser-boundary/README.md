# REF／REFBYNAMEの引数解析と停止位置

[ケース別記録](index.json)

本家v24と公開PyEmuera 3.0.0の保存ログでは、再束縛を試した8ケースすべてが14行目で停止しました。対照のCALL 2件では参照先への書き込み後に完了マーカーが出ています。本家の指定版ソースでは、引数検査が同一トークンに識別子とカンマの両方を要求します。ソース箇所は同梱のEmuera原本から照合できます。再束縛後の書き込みは観測されていないため、集約ケースの歴史判定は未検証です。

# REF and REFBYNAME argument parsing and stop location

[Case record](index.json)

The saved Native v24 and public PyEmuera 3.0.0 histories stop on line 14 in all eight rebinding cases. Both CALL controls reach the completion marker after writing through the reference. The parser in the bundled Native source requires the same token to be both an identifier and a comma. The historical aggregate retains its unverified verdict for writes after rebinding.

~~~sh
python -I -B evidence/refcommand-parser-boundary/check_refcommand.py SURVEY.zip
~~~


## 同梱の入力でCLIを再実行 / Replay the bundled inputs

WindowsとPython 3.12.10で、元のERB・ERH・設定を調査ZIPから復元します。公開3.0.0と開発候補886f・1c0cの双方で、参照先へ書き込むCALL対照2件と、14行目で停止するREF・REFBYNAMEの8件を照合できます。

On Windows with Python 3.12.10, the runner restores the original ERB, ERH and configuration from the survey ZIP. It checks the two CALL write-through controls and the eight REF/REFBYNAME cases that stop at line 14 in public 3.0.0 and development candidates 886f and 1c0c.

~~~text
python -I -B evidence/refcommand-parser-boundary/replay_refcommand.py SURVEY.zip PYEMUERA.pyz NEW-RECEIPT.zip --survey-sha256 SURVEY_SHA256
~~~

実行するケースを絞るには `--case REFCOMMAND210_01` を追加します。再束縛後の書き込みを対象とした集約ケースは、停止後の観測が得られていないため未検証です。

Add `--case REFCOMMAND210_01` to run a single case. The aggregate case for writes after rebinding remains unverified because the parser stops before that observation.