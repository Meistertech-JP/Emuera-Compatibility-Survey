# STRLENSU の半角空白と補助平面文字

[English](#strlensu-ascii-space-and-supplementary-character)

半角空白1文字を返すヘルパーを、式形と命令形で各1回評価しました。本家、公開3.0.0、開発候補f034のすべてが長さ1を返しました。式形はRESULTを保持し、命令形はRESULT:0に書き込みました。両方でRESULT:1とRESULTS:0を保持し、終了前のマーカーに到達しました。本家の自然終了は未観測です。

補助平面文字 U+1F600 は保存済みの FUNCTION276 で式形・命令形とも長さ2でした。本家の Creator.cs 116行で登録された StrlenuMethod は Creator.Method.cs 2123行で .NET の文字列長を返します。結果はUTF-16コード単位の数です。[原ログと根拠](readback.json)

保存結果は調査ルートから下記の検証器で照合できます。再実行時は、比較時と同じSHAの実行体、共有ロック、既存の出力親フォルダーを指定します。

~~~text
python -B evidence/boundary-observations/verify.py .
python -B evidence/boundary-observations/strlensu/run.py --native EMUERA_EXE --public PUBLIC_PYZ --candidate CANDIDATE_PYZ --lock-dir LOCK_DIR --out OUTPUT_PARENT
~~~

# STRLENSU ASCII space and supplementary character

[日本語](#strlensu-の半角空白と補助平面文字)

Native, public 3.0.0 and f034 each returned length 1 for a single ASCII space. Both forms evaluated the helper once and preserved RESULT:1 and RESULTS:0. The expression preserved RESULT:0, and the command wrote the result to RESULT:0. All runs reached the final marker. Native natural exit was unobserved.

Archived FUNCTION276 results show length 2 for U+1F600 in both forms. Native registers StrlenuMethod in Creator.cs at line 116. Its implementation returns the .NET string length in Creator.Method.cs at line 2123, measured in UTF-16 code units. Use the commands above to verify the archive or replay with the pinned engines and shared lock. [Raw evidence and provenance](readback.json)
