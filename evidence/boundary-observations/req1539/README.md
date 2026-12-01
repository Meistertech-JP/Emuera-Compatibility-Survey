# REQ1539 の破損ファイル比較

[English](#req1539-character-save-comparison)

各実行体の `SAVECHARA` で生成したファイルを、正常条件と破損条件の同じ論理名・保存先に配置しました。破損条件ではファイル内容だけを不正なヘッダーに置き換えています。両条件で式形の `FIND_CHARADATA` は1件を返し、RESULTの3要素を保持し、RESULTS:0にファイル名を書きました。引数のヘルパーは1回呼ばれ、後続マーカーにも到達しました。

`CHKCHARADATA` は正常時に0とメタデータ、破損時に4を返しました。破損時のメッセージは本家と開発候補f034で一致し、公開3.0.0は英語の別文でした。本家の自然終了は未観測です。[原ログと来歴](readback.json)

調査ルートから `python -B evidence/boundary-observations/verify.py .` を実行すると、保存済みの入力、ログ、観測値を照合できます。Windows実機での再実行には、固定SHAの3実行体、共有ロックディレクトリ、既存の出力親ディレクトリを指定します。試行ごとに新規フォルダーを作ります。

~~~text
python -B evidence/boundary-observations/req1539/run.py --native EMUERA_EXE --public PUBLIC_PYZ --candidate CANDIDATE_PYZ --lock-dir LOCK_DIR --out OUTPUT_PARENT
~~~

# REQ1539 character save comparison

[日本語](#req1539-の破損ファイル比較)

Each engine generated its own character save. The intact and corrupted trials used the same logical filename and storage location. The corrupted file held deliberately invalid header bytes. In both trials, the expression form of `FIND_CHARADATA` returned one, preserved the three RESULT slots, wrote the logical name to RESULTS:0, evaluated the helper once, and reached the continuation marker.

`CHKCHARADATA` returned zero with the intact file's metadata and four for the corrupted file. The Native and f034 messages matched on corruption. PyEmuera 3.0.0 used a different English message. Native natural exit was unobserved. [Raw-log links and provenance](readback.json)

Run `python -B evidence/boundary-observations/verify.py .` from the survey root to verify the archived evidence. For a new Windows run, use the command above with the pinned executables, the shared lock directory and an existing output parent.

## 生成済みセーブの先頭1バイトを変更 / Mutating the intact save’s first byte

追試では、各実行体が生成した正常セーブの先頭1バイトだけを反転し、残りの内容と長さを保持しました。どの実行体も引き続き1件を列挙し、CHKCHARADATAは4を返しました。開発候補のメッセージは本家と一致しました。上記コマンドに `--header-only` を追加すると、同梱の正常セーブからこの追試を再実行できます。[追試の原票](header-corruption/readback.json)

A follow-up flipped only the first byte of each engine-generated intact save and retained all remaining bytes and the length. All engines still enumerated one entry and CHKCHARADATA returned 4. The message matched between Native and f034. Add `--header-only` to the command above to replay this condition using the included intact saves. [Follow-up evidence](header-corruption/readback.json)
