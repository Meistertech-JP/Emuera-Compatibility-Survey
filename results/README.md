# Finite survey: neutral data index

[日本語](#日本語)

This index records the reported classifications from the finite Emuera1824+v24 / PyEmuera 3.0.0 survey. It is a projection of the source registers, not a collection of original evidence or proof of full compatibility. The entries in `survey.json` retain the original projection's `unresolved_not_in_candidate` and `not_established` markers; these markers do not describe evidence added later. Separate indexes and [representative evidence](../differences/representative-20261116/README.en.md) link selected cases to saved material. [The PRINTDATA-family set](../evidence/printdata-61-20261117/README.md) also contains 61 saved cases. These collections do not establish the remaining entries.

## Files

The [main scenario evidence map](SURVEY_CASE_EVIDENCE_MAP.json) follows all 2,898 original verdicts and targets. Look up a case ID, then resolve its pointers in the files named at the top of the map. Input hashes lead to byte-identical copies in `input_paths_by_sha256`. Historical reader excerpts, reviewed public files and shared run outputs have separate fields. The [coverage totals](SURVEY_EVIDENCE_STATUS.json) include the map digest. Run `python -I results/verify_case_evidence_map.py` from the repository root to check the joins and the bundled file hashes offline.

The case audit references are retained in the candidate as the deterministic gzip-compressed, JSONL file `case-audit-public.jsonl.gz`. It contains only case IDs, historical verdicts, the input and output file references used by the map, and supplemental evidence links. Those paths are relative to this candidate. The full private audit record and its unrelated review fields are not included. Each case groups input references as `byte_match_only`, `shared_inputs`, and `case_linked_evidence`, while per-engine historical outputs and supplemental provenance remain separate. A byte match only proves that a same-byte file is available. Shared-batch files and case-linked evidence are not automatically asserted to be the original scenario condition. The 20 frozen array receipts separately identify the case-specific ERB input hash checked against both archived engine runs, plus the 60 archived engine output files. These receipts do not establish reproduction of all scenario conditions or environments. Historical `verdict` values are unchanged. Run `python -B results/repair_from_case_audit.py` to reproduce the map and status files from the bundled audit references, then `python -B tools/survey_browser/build_survey_browser.py` to regenerate the browser. Both commands work from a standalone candidate copy.

The `ARRAYMUTATION180_ARRAYSHIFT`, `ARRAYMUTATION180_ARRAYREMOVE`, and `ARRAYMUTATION180_ARRAYCOPY` cards link the existing shared fixture-layout record, Native U0159/U0162 receipts, Native U0158 log, and historical PyEmuera U0163 log. The fixture and Native configuration hashes are linked as shared batch inputs, not per-case exclusive fixtures. The batch logs include markers MUT0–MUT17. The Native receipts report that the processes had not exited after five seconds and no exit code was observed before cleanup. The historical PyEmuera log has no paired original-input receipt in this reference set. These links add no run or verdict claim; the three historical verdicts remain unchanged.

The four `CHARARRAYINVOKE_*` cards link the retained `chara-array-invocation-161` batch fixture and logs. Their marker selectors distinguish CMATCH expression/command and INRANGECARRAY expression/command cases. The Native log hash is recorded identically for two runs; the historical PyEmuera output is pinned to the public 3.0.0 Pyz SHA-256. Both logs cover the shared CHARARRAY0–23 batch, and the Native natural exit was not observed. The fixture and logs are copied byte-for-byte from pinned product commit `5eff58ea76ff329def28b299975d1ea1d35f6581`, manifest SHA-256 `4f1082fd9e493ff489945198938f8b2d3b26f797eee4335472cf413df46c4305`. Existing case verdicts are unchanged.

The `THROW01` and `ASSERT02` cards link the retained `throw-stop-20261113-62` and `assert-command-20261113-111` stop observations. THROW01 stops at ERB line 3 after BEFORE_THROW and both engines include THROW_MARKER in the diagnostic; the Native window and the public 3.0.0 E_SCRIPT stderr differ in form. ASSERT02 compares debug-enabled ASSERT 0: two identical Native debug runs and the public `--debug` run stop after TRACE_BEFORE_ASSERT, while the normal-mode Py run is exploratory and outside the verdict basis. Clean originals are copied byte-for-byte; the Native probe receipts and display crop stay private with their SHA-256 values pinned in the linked manifests. Existing case verdicts are unchanged.

The `SAVEIO204_delete_readonly` card links the frozen `save-io-boundaries-20261113-204` delete_readonly observation and the product replay indexed at commit `635ec6bee0d22d8b945c44d6d5b7c1336d099656`. The original input, setting and slot digests are pinned in the linked manifest. Both Native logs embed the observing run's private save path, so the public copies are masked derived excerpts that replace only that path with the engine-relative `save03.sav`; the original log SHA-256 values are retained alongside them. The public 3.0.0 side records the E_INTERNAL PermissionError stop and its pre-command log. The historical different_scoped verdict is unchanged.

The `INITRAND260_word_narrowing` and `INITRAND260_negative_index` cards link the retained `initrand-index-narrowing-20261113-260` batch: one shared ZZ260 input, two identical Native runs and the public 3.0.0 stop at ERB line 19. The comparison record is republished with masked run paths and its parent-review status retained verbatim; product commit `d983a6dc7921a224a1a1cd3efdcd36e5df749abe` replays the recovered input and reproduces the Native original log `8f6bfe64d12daaa77a864bd27f23beddb745bfa90ea32ea6dae7905ebc637575` byte-for-byte. Both historical verdicts are unchanged.

Of the 1,592 cases with no files listed in the 2,412-case run-output index, 399 have a public excerpt. Follow `public_observation_pointer` in the main evidence map. There are 308 cases with excerpts for both engines, 23 for Emuera only, and 68 for PyEmuera only. The [case register](../evidence/case-register-2898-20261117/README.md) also records comparison descriptions and observation limits where available.

The [run output index](run-output-availability-2412.json) covers the 2,412 main scenarios outside the 486 saved observations. Look up the case ID, then open a repository-relative path under the engine's `files` and verify its SHA-256. An empty list means this check found no bundled byte-identical copy of a run-bound output. A single run can serve several cases. Check the output for the particular value, marker or diagnostic before drawing a conclusion about that case.

- `survey.json`: typed targets, main scenarios, supplemental work items, supplemental registered modes, and grammar cases. A `null` verdict or phase means that the source index did not supply that field; it is not an inferred pass or failure.
- `../differences/catalog.json`: the 1,071 main and 65 grammar differences in the original difference index, plus the 48 `different_scoped` supplemental modes derived separately from the six supplemental registers. These populations overlap in meaning and must not be added to infer a unique bug count.
- [`../evidence/case-register-2898-20261117/`](../evidence/case-register-2898-20261117/README.md): recorded conditions and limits for the main cases, with non-included or withheld fields marked. Search a catalog case ID using `python -B tools/query.py CASE_ID`; the returned references do not make withheld originals available.

Run `python -B tools/query.py --case-evidence CASE_ID` to list a main case's input, output and supplementary evidence paths, with local size and SHA-256 checks. The output distinguishes historical references from later observations and points to the case-specific scope. The [comparison harness](../harness/README.md) describes live execution of supported plans.
- `evidence-index.json`: links selected cases and their historical IDs to separately retained evidence; it does not imply that other cases are covered. The evidence directory has its own manifest and verification instructions.
- `manifest.json`: SHA-256 and size of the two data files. The manifest detects accidental changes relative to its recorded hashes; it is not a digital signature or an independent assertion of origin.
- `verify.py`: checks data structure, classification counts, links, declared hashes and a bounded sensitive-text screen without the source survey or network.
- `test_verify.py`: isolated positive and negative controls for the verifier. Uses disposable files under this directory.
- `build_from_frozen.py`: projects a separately supplied source tree and private freeze ledger into these files and writes a source-pointer mapping to an explicitly specified private path. The provenance output must be outside both the candidate and the tool repository; the candidate and source must be separate, non-nested directories. It does not ship or fetch that source tree or private mapping. Read `--help` before use.

Run from any working directory with Python 3.9 or later:

```text
python -B results/verify.py
python -B results/test_verify.py
```

The command paths above assume the current directory is the candidate root; alternatively use the full path to each script. Verification checks the dataset as distributed, not original runtime observations, full semantic sufficiency, the authenticity of the manifest, or every possible secret. A case can refer to more than one typed target. The registered preprocessing target for `RENAMEEDGE01` is outside the 694-target population and is explicitly retained.

## 日本語

[主シナリオ証拠台帳](SURVEY_CASE_EVIDENCE_MAP.json)で全2,898件の元判定と型付き対象をケースIDから追跡できます。各ポインターの参照先ファイルは台帳の冒頭にあります。入力と同じバイト列を持つ同梱ファイルは、入力のSHA-256で `input_paths_by_sha256` を引くと見つかります。過去の閲覧版にあった抜粋、照合済みの同梱原票、共有実行の出力には、それぞれ別の欄があります。[集計](SURVEY_EVIDENCE_STATUS.json)に台帳のSHA-256を収録しています。リポジトリ直下で `python -I results/verify_case_evidence_map.py` を実行すると、台帳間の対応と同梱原票のハッシュをオフラインで再検証できます。

2,412件を対象とする実行出力索引で両エンジンのファイル欄が空の1,592件のうち、399件に公開抜粋があります。主シナリオの証拠マップで `public_observation_pointer` を参照してください。両エンジンの抜粋があるものは308件、本家のみは23件、PyEmueraのみは68件です。[ケース台帳](../evidence/case-register-2898-20261117/README.ja.md)でも、記録があるケースの比較記述と観測の制限を確認できます。

[実行出力索引](run-output-availability-2412.json)は、保存観測486件を除く主シナリオ2,412件を対象とします。ケースIDで検索し、各エンジンの `files` にあるリポジトリ相対パスとSHA-256で同梱ファイルを照合できます。空の配列は、この照合で実行と結び付いた出力と同じバイト列を同梱物から確認できなかったことを示します。複数ケースが同じログを共有することがあるため、各条件に到達したかは、該当する値・マーカー・診断まで読んで判断してください。

この索引は有限範囲の調査台帳から判定と識別子を抽出したものです。`survey.json` の `unresolved_not_in_candidate` と `not_established` は投影当時の記録で、後から追加された証拠の有無を示すものではありません。別の索引や[代表的な一部の証拠](../differences/representative-20261116/README.ja.md)から、選定したケースの保存資料を参照できます。[PRINTDATA系の証拠](../evidence/printdata-61-20261117/README.ja.md)には61ケースを収録しています。これらは残りの項目を検証できることを意味しません。

ケース監査の参照は、決定的にgzip圧縮したJSONL `case-audit-public.jsonl.gz` として候補内に収録しています。MAPが照合に使うcase ID・過去の判定・入力と出力のファイル参照・補足証拠リンクだけを含み、各パスはこの候補からの相対パスです。非公開監査記録の他の審査フィールドは収録していません。入力参照はケースごとに `byte_match_only`、`shared_inputs`、`case_linked_evidence` に分けています。同一バイト列のファイルが見つかることだけでは、そのファイルが元の条件として割り当てられたとは判断しません。共有バッチ資料とケース紐付け資料も、元シナリオの条件として自動認定しません。凍結配列の20レシートは、両エンジンの保存実行で同じケース別ERB入力ハッシュが確認された資料として別記し、60個の保存出力とともに参照できます。これらから全条件・環境を含むシナリオ再現を主張しません。過去の `verdict` は保持します。`python -B results/repair_from_case_audit.py` で候補内の監査参照からMAPとSTATUSを再生成し、続けて `python -B tools/survey_browser/build_survey_browser.py` でブラウザーを再生成できます。どちらも単独展開した候補で実行できます。

`ARRAYMUTATION180_ARRAYSHIFT`・`ARRAYMUTATION180_ARRAYREMOVE`・`ARRAYMUTATION180_ARRAYCOPY`の各カードから、既存のfixture-layout、Native U0159/U0162レシート、Native U0158ログ、過去PyEmuera U0163ログを参照できます。fixtureと本家設定のhashは共有バッチ入力として分類し、各ケース専用入力とは扱いません。両ログはMUT0〜MUT17を含むバッチ出力です。本家レシートでは5秒後もプロセス未終了・終了コード未観測で、後処理で終了したことを確認できます。過去PyEmueraログには対応する元入力レシートがこの参照セットにありません。参照の追加は新たな実行・判定を意味せず、3件の過去判定を維持します。

4件の `CHARARRAYINVOKE_*` カードには、保持済みの `chara-array-invocation-161` バッチfixture・ログを結び付けました。マーカー選択をCMATCHの式/命令形式とINRANGECARRAYの式/命令形式に分けています。本家ログは2回のSHAが一致し、過去PyEmuera出力は公開3.0.0 PyzのSHA-256で固定しています。両ログはCHARARRAY0〜23を含む共有バッチで、本家の自然終了は未観測です。fixture・ログはproduct commit `5eff58ea76ff329def28b299975d1ea1d35f6581`、manifest SHA-256 `4f1082fd9e493ff489945198938f8b2d3b26f797eee4335472cf413df46c4305`に含まれる原票からバイト単位で保持しています。過去判定は変更していません。

`survey.json` は主対象694
`THROW01`と`ASSERT02`のカードには、保持済みの `throw-stop-20261113-62`・`assert-command-20261113-111` 停止観測を結び付けました。THROW01はERB 3行目のTHROWでBEFORE_THROWの後に停止し、両エンジンとも診断にTHROW_MARKERを含みます。本家はGUI診断、公開3.0.0は終了コード1とE_SCRIPTのstderrで、診断形式は異なります。ASSERT02はdebug有効のASSERT 0の比較で、本家2回同一のdebugログと公開 `--debug` 実行がTRACE_BEFORE_ASSERTの後に停止します。通常モードのPy実行は探索的で判定根拠外です。無加工公開はcleanな原票のバイト単位複製で、本家probe・表示cropは非公開保持としSHA-256を各manifestに固定しています。過去判定は変更していません。

`SAVEIO204_delete_readonly`のカードには、凍結済み `save-io-boundaries-20261113-204` のdelete_readonly観測と、商品コミット `635ec6bee0d22d8b945c44d6d5b7c1336d099656` で索引した再生記録を結び付けました。原入力・設定・スロットの各SHA-256はリンク先manifestに固定しています。本家2回のOSエラーログには観測runの私的saveパスが埋め込まれるため、公開分はそのパスのみをエンジン相対の `save03.sav` へ置換したマスク派生で、元ログのSHA-256を併記して保持します。公開3.0.0側はE_INTERNALのPermissionError停止とコマンド前ログを記録しています。過去のdifferent_scoped判定は維持します。

`INITRAND260_word_narrowing`・`INITRAND260_negative_index`のカードには、保持済みの `initrand-index-narrowing-20261113-260` バッチ（共有ZZ260入力1件、本家2回同一実行、公開3.0.0のERB 19行目停止）を結び付けました。比較票はrunパスをマスクした派生で、親審査時のステータスもそのまま収録しています。商品コミット `d983a6dc7921a224a1a1cd3efdcd36e5df749abe` の再生出力は本家原ログ `8f6bfe64d12daaa77a864bd27f23beddb745bfa90ea32ea6dae7905ebc637575` と全文一致します。両カードの過去判定は変更していません。

過去判定は変更していません。

`survey.json` は主対象694、主シナリオ2,898、補助16項目と83登録モード、別枠の構文114ケース・342登録モードを格納します。`null` は元の索引に該当フィールドがないことを示し、成功や失敗ではありません。登録モード数はプロセス起動回数ではありません。

`../differences/catalog.json` は元の差異索引にある主1,071・構文65件と、補助登録簿から別途抽出した差異48モードを収録します。これらの合計は固有バグ数ではありません。694対象の必要比較完了も完全互換性を意味しません。

[2,898ケースの記録](../evidence/case-register-2898-20261117/README.ja.md)には、主ケースの条件と制限を記載し、非同梱または保留した欄を明示しています。差異索引のケースIDは `python -B tools/query.py CASE_ID` で検索できますが、参照があることは非公開の原票を読めることを意味しません。

`python -B tools/query.py --case-evidence CASE_ID` で、主ケースの入力・出力・補足資料の参照先を取得できます。同梱ファイルのサイズとSHA-256を照合し、元の試行と後続観測を別欄で示します。実機での再実行方法は、対応する計画について[比較ハーネス](../harness/README.ja.md)をご覧ください。

`build_from_frozen.py` の非公開来歴出力先には、候補およびツールのリポジトリ外を指定します。候補と凍結済み原本も互いに入れ子にしません。

候補ルートから `python -B results/verify.py` で元ディレクトリ不要の検証を実行できます。`python -B results/test_verify.py` は候補内に一時コピーを作って改変等の負例を試し、終了時に削除します。検証は件数、分類、参照、データの整合性を対象とし、元の実測・意味論・公開可否を証明するものではありません。原本のSHAと各JSONポインターの対応表は候補に含まれていません。
# OPCONT268 archived observations / 保存観測

The [OPCONT268 index](../evidence/opcont268-historical/index.json) identifies the fixture, settings, engine digests and raw output line ranges for 33 historical scenarios. The selected results and helper-event order agree in 31 scenarios and differ in two. Native natural exit was unobserved. The two later isolated replays remain linked separately.

[OPCONT268索引](../evidence/opcont268-historical/index.json)で、過去の33シナリオに対応するfixture、設定、エンジンのSHA-256、原ログの行範囲を確認できます。比較対象の出力と補助イベントの順序は31件で一致し、2件で差がありました。本家の自然終了は未観測です。その2件の後日再実行は別の証拠リンクから参照できます。

The [operator run index](../evidence/operator264-265-historical/index.json) links 43 cases to archived inputs, outputs, and 129 run receipts. One case stopped during loading in all three runs. The [Phase 2 index](../evidence/phase2-historical-readback/index.json) covers 17 scalar-function and display cases. The [math-method index](../evidence/math-method-historical/index.json) records the shared fatal stop line and the diagnostic differences for three cases.

[演算子の実行索引](../evidence/operator264-265-historical/index.json)は、43件の入力・出力と129回の実行記録を結び付けています。うち1件は3回とも読み込み中に停止しました。[フェーズ2の索引](../evidence/phase2-historical-readback/index.json)ではスカラー関数と表示の17件を、[数値メソッドの索引](../evidence/math-method-historical/index.json)では停止行の一致と診断表現の差があった3件を参照できます。

The browser links 33 OPCONT262 cases and 10 OPISOLATED263 cases to later results obtained with corrected observation expressions. The archived verdicts still describe the original attempts. The two indexes record the observer changes and the corresponding follow-up cases. [OPCONT262 follow-ups](../evidence/opcont262-followup/index.json) · [OPISOLATED263 follow-ups](../evidence/opretry267-historical/index.json)

ブラウザーでは、OPCONT262の33件とOPISOLATED263の10件から、観測用の式を修正した後続試行の出力を確認できます。旧判定は元の試行に対応しています。修正箇所と後続ケースの対応は索引で確認できます。[OPCONT262後続試行](../evidence/opcont262-followup/index.json) · [OPISOLATED263後続試行](../evidence/opretry267-historical/index.json)

Reference the [CSV string cases](../evidence/csv-string-historical/index.json) and [CARRAY cases](../evidence/carray-historical/index.json) for archived inputs and engine streams. The CARRAY index distinguishes engine output from launcher records and records where an engine log stops at an earlier snapshot. The [Native graphics phase observations](../evidence/graphics-gui-phases-20261125/README.md) cover background clearing and sprite movement.

[CSV文字列の索引](../evidence/csv-string-historical/index.json)と[CARRAYの索引](../evidence/carray-historical/index.json)では、使用した入力とエンジン出力を参照できます。CARRAYでは、起動器の記録をエンジン出力と区別し、ログが途中までのスナップショットである場合を明記しています。背景削除・スプライト移動の実画面は[本家GUIの段階別観測](../evidence/graphics-gui-phases-20261125/README.ja.md)に記録しています。

## Native GSAVE and GLOAD exact-input replay / 本家の画像保存・読み戻しの再実行

[Replay receipts](../evidence/graphics232-native-replay-20261125/index.json) record two Native executions of each historical case. The logs matched the corresponding archived logs byte for byte. All four runs produced the same [4 × 3 PNG](../evidence/graphics232-native-replay-20261125/img0232.png). The harness cleaned up the owned process after each run. These observations cover the saved file and the values in the logs. The historical verdicts remain unchanged.

[再実行記録](../evidence/graphics232-native-replay-20261125/index.json)には、当時の入力で各ケースを2回ずつ実行した条件と結果を収録しています。ログは各ケースの保存原票とバイト単位で一致し、4回とも同じ[4 × 3のPNG](../evidence/graphics232-native-replay-20261125/img0232.png)を生成しました。各回ともハーネスが所有プロセスを終了しました。確認範囲は保存ファイルとログの値です。歴史的判定は保持しています。

Run from the repository root on Windows. Use the shared lock directory and a fresh output directory. / Windowsでリポジトリ直下から実行します。共有ロックディレクトリと新しい出力先を指定します。

```powershell
python -B harness/replay_graphics232_exact.py . <NativeExe> <SharedLockDirectory> <NewOutputDirectory>
```

## Loop and stopped-state observations / ループと異常停止後の観測

The [loop and SWAP evidence](../evidence/loop-and-stopped-state-historical/index.json) contains the original fixtures and engine observations. For `DOLOOP259_BREAK_SUPPRESSION`, both Native runs, the original CLI run, and the two new CLI replays produce the same complete `OUTPUTLOG`. In a copy of the bundled `doloop/inputs` directory, create an empty `CSV` directory and run `python -I <PyEmuera.pyz> --debug .`. For `SWAP`, the debugger reads two global cells after the failing second index and after a successful control. The debugger records cover those two cells.

[ループ・SWAPの証拠](../evidence/loop-and-stopped-state-historical/index.json)から、元のfixtureと両エンジンの観測を参照できます。`DOLOOP259_BREAK_SUPPRESSION` では、本家の2回、過去のCLI 1回、今回のCLI 2回で、完全な `OUTPUTLOG` が一致しました。同梱の `doloop/inputs` を作業先にコピーし、空の `CSV` フォルダーを作って `python -I <PyEmuera.pyz> --debug .` を実行できます。`SWAP` のデバッガー記録は、2番目の添字で異常停止した場合と正常対照で、グローバル変数の2要素を読み取った結果です。
