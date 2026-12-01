# 原入力・観測と再実行範囲

過去の107ケース・113条件の直接証拠を、公開版PyEmuera 3.0.0と開発版c038bb81で再実行しました。公開版の終了コードと保存出力はこの範囲の全条件で一致しました。現候補は本家の保存履歴と39条件で原バイト一致、63条件で停止行・診断・直前出力が一致しました。残る11条件では、ERBの1つのPRINTFORMLが本家画面で折り返された箇所を確認し、論理行として連結すると観測値が一致しました。元の折り返しと過去の判定は索引に残ります。

この107ケース・113条件は、`observed-boundary-original-historical`、`inrange-config-original-historical`、`compound-248-original-historical`の3グループを対象にした過去の実行範囲です。**全元条件を再現した結果ではありません。** とくにTIMESの旧実行だけは条件設定に誤りがありました。補正済み条件と公開版・候補版のreadbackは[補正済みTIMES readback](../times-destination-sideeffect-20261114-corrected/readback.json)を参照してください。

残る4グループの58ケースは、directory collisionの4ケースと、それを除外した非collisionの54ケースに分けて再実行できます。54件用と4件用の独立した入口を使い、両方のモード間で重複しません。旧107ケース用の`replay_direct.py`と`verify_direct.py`は正本indexがピンする原バイトを維持しています。

別経路10件には、時刻窓、入力待ち、GUI入力命令へのCLI応答、観測器補正、到達不能な命令の処理範囲、保存形式別の観測を含みます。本家の保存観測を比較に使いました。無同期の時計値や到達していない事後状態に関する結論は出していません。

## 再実行コマンド

公開survey ZIPから実行し、各モードに別々の空の出力先を指定してください。公開版と候補版は既存のSHA-256ピンで確認されます。

従来の107ケース・113起動:

    python -I evidence/direct-conditions-and-bounded-routes/check.py SURVEY.zip
    python -I evidence/direct-conditions-and-bounded-routes/replay_direct.py SURVEY.zip RELEASE.pyz CANDIDATE.pyz DIRECT_RUNS
    python -I evidence/direct-conditions-and-bounded-routes/verify_direct.py DIRECT_RUNS
    python -I evidence/direct-conditions-and-bounded-routes/verify_direct_wraps.py SURVEY.zip DIRECT_RUNS

10代替経路:

    python -I evidence/direct-conditions-and-bounded-routes/replay_p37.py SURVEY.zip RELEASE.pyz CANDIDATE.pyz CLOCK_RUNS
    python -I evidence/direct-conditions-and-bounded-routes/replay_boundaries.py SURVEY.zip EMUERA.zip CANDIDATE.pyz BOUNDARY_RUNS
    python -I evidence/direct-conditions-and-bounded-routes/replay_waits.py SURVEY.zip RELEASE.pyz CANDIDATE.pyz WAIT_RUNS
    python -I evidence/direct-conditions-and-bounded-routes/replay_click_and_observers.py SURVEY.zip RELEASE.pyz CANDIDATE.pyz FOLLOWUP_RUNS
    python -I evidence/direct-conditions-and-bounded-routes/replay_loadglobal.py SURVEY.zip RELEASE.pyz CANDIDATE.pyz LOAD_RUNS

追加の非collision 54ケース・54起動:

    python -I evidence/direct-conditions-and-bounded-routes/replay_additional.py SURVEY.zip RELEASE.pyz CANDIDATE.pyz ADDITIONAL_RUNS
    python -I evidence/direct-conditions-and-bounded-routes/verify_additional.py ADDITIONAL_RUNS

directory collision 4ケース・4起動:

    python -I evidence/direct-conditions-and-bounded-routes/replay_collisions.py SURVEY.zip RELEASE.pyz CANDIDATE.pyz COLLISION_RUNS
    python -I evidence/direct-conditions-and-bounded-routes/verify_collisions.py COLLISION_RUNS

追加replayは旧`replay_direct.py`のcapture/比較関数を4グループ用ローダーと組み合わせて再利用します。collision入口では各エンジンの一時ルートに`txt07.txt/`と`.pyemuera/text-root/txt07.txt/`を作成し、起動後も両方がディレクトリであることを確認します。fixtureと54/4件の排他選択だけを小さく確認する場合:

    python -I -B evidence/mixed-text-array-original-historical/check_collision_fixture.py

追加検証は、保存済みacceptanceの全ケースについて分類結果、候補終了コード、起動経路、stdout/stderr/log全体のSHA-256を`additional-replay-expected.json`と照合します。件数とJSON形状だけを確認するものではなく、再captureで応答が変われば失敗します。この期待値表は旧`runs`/`runs-directory-collision`の`replay.json`と`scoped-readback.json`から作成し、新規実測はしていません。

# Original inputs, observations, and replay scope

The historical direct-evidence run covered 107 cases / 113 conditions with public PyEmuera 3.0.0 and development build c038bb81. Public-build exit codes and stored outputs matched for every condition in that scope. The candidate matched 39 native histories byte for byte and matched the stop line, diagnostic, and preceding output in 63 conditions. For the remaining 11, an archived display wrap from one PRINTFORML statement was joined to compare the logical line. The original wrap and historical verdict remain in the index.

Those 107 cases / 113 conditions cover only three groups: `observed-boundary-original-historical`, `inrange-config-original-historical`, and `compound-248-original-historical`. **They do not represent a replay of all original conditions.** The historical TIMES run alone used an incorrect condition setup. See the [corrected TIMES readback](../times-destination-sideeffect-20261114-corrected/readback.json) for the corrected conditions and public/candidate observations.

The remaining four groups contain 58 cases: four directory-collision cases and 54 non-collision cases. Separate entry points select the 54 cases and four collisions; the 54-case loader filters collision IDs using their recorded preconditions. The original `replay_direct.py` and `verify_direct.py` bytes pinned by the authoritative index remain unchanged for the legacy 107-case run.

Ten alternate routes cover clock windows, input waits, the CLI response to GUI input commands, observer corrections, source-proven unreachable operations, and save-format-specific observations. Comparisons use archived Native observations. No conclusion is drawn from unsynchronized clock values or unreachable post-state.

## Replay commands

Run from the extracted public survey ZIP and give each mode a separate empty output directory. The public and candidate binaries are checked against their pinned SHA-256 values.

Legacy 107 cases / 113 launches:

    python -I evidence/direct-conditions-and-bounded-routes/check.py SURVEY.zip
    python -I evidence/direct-conditions-and-bounded-routes/replay_direct.py SURVEY.zip RELEASE.pyz CANDIDATE.pyz DIRECT_RUNS
    python -I evidence/direct-conditions-and-bounded-routes/verify_direct.py DIRECT_RUNS
    python -I evidence/direct-conditions-and-bounded-routes/verify_direct_wraps.py SURVEY.zip DIRECT_RUNS

Ten alternate routes:

    python -I evidence/direct-conditions-and-bounded-routes/replay_p37.py SURVEY.zip RELEASE.pyz CANDIDATE.pyz CLOCK_RUNS
    python -I evidence/direct-conditions-and-bounded-routes/replay_boundaries.py SURVEY.zip EMUERA.zip CANDIDATE.pyz BOUNDARY_RUNS
    python -I evidence/direct-conditions-and-bounded-routes/replay_waits.py SURVEY.zip RELEASE.pyz CANDIDATE.pyz WAIT_RUNS
    python -I evidence/direct-conditions-and-bounded-routes/replay_click_and_observers.py SURVEY.zip RELEASE.pyz CANDIDATE.pyz FOLLOWUP_RUNS
    python -I evidence/direct-conditions-and-bounded-routes/replay_loadglobal.py SURVEY.zip RELEASE.pyz CANDIDATE.pyz LOAD_RUNS

Additional 54 non-collision cases / 54 launches:

    python -I evidence/direct-conditions-and-bounded-routes/replay_additional.py SURVEY.zip RELEASE.pyz CANDIDATE.pyz ADDITIONAL_RUNS
    python -I evidence/direct-conditions-and-bounded-routes/verify_additional.py ADDITIONAL_RUNS

Four directory-collision cases / four launches:

    python -I evidence/direct-conditions-and-bounded-routes/replay_collisions.py SURVEY.zip RELEASE.pyz CANDIDATE.pyz COLLISION_RUNS
    python -I evidence/direct-conditions-and-bounded-routes/verify_collisions.py COLLISION_RUNS

The additional replay reuses the original `replay_direct.py` capture/comparison function with a loader for the four added groups. The collision entry creates `txt07.txt/` and `.pyemuera/text-root/txt07.txt/` in each engine's temporary root, then verifies both remain directories after process exit. To check the fixture and disjoint 54/4 selection without launching either engine:

    python -I -B evidence/mixed-text-array-original-historical/check_collision_fixture.py

The additional verifier compares every retained case's classified outcome, candidate exit code, launch route, and SHA-256 for all candidate streams against `additional-replay-expected.json`. It therefore rejects changed responses even when the replay still has the expected shape and count. The baseline was derived from the retained acceptance `runs` and `runs-directory-collision` `replay.json` plus `scoped-readback.json`; no new replay was run to create it.

The historical 107-case results and the corrected TIMES condition are separate records. Keep them distinct from any new 54-case or four-case collision replay.
