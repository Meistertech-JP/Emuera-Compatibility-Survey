# 本家基準の再生結果

[English](README.md)

候補 `59492793` では、主シナリオ2,214件、構文114件、補助83モードで、両OSの結果が観測範囲内で本家の保存出力と一致しました。主シナリオの残り684件は判定に必要な観測が不足しています。[最新の再生原票](final-59492793.json)

Emuera 1.824+v24の保存観測を、WindowsとLinuxでPyEmuera 3.2.0と照合しました。各回の照合では両OSで同じ実行物を使い、ケースごとの条件キーと判定が一致しました。

候補 `b786d4dd` では、主シナリオ・構文・補助試験の3リストを両OSで全件実行しました。下表はその結果です。補助試験の出力のうち、実行環境に固有のパスを含む46種の生データは、SHA-256と理由を[補助試験の原票索引](supplemental-streams-b786d4dd.zip)に記録しています。[実行物と各リストの原票](final-b786d4dd.json)

| 再生リスト | 件数 | 観測範囲で一致 | 不一致 | 未確認 |
|---|---:|---:|---:|---:|
| 主シナリオ | 2,898 | 2,080 | 25 | 793 |
| 構文 | 114 | 114 | 0 | 0 |
| 補助試験 | 83実行モード | 83 | 0 | 0 |

構文114件と補助83モードは候補 `0d22fcfc` で両OSから再生しました。条件キー、本家の期待値、観測点ごとの判定がOS間で一致しています。[構文の原票](../syntax-diagnostics-review05/syntax-replays-0d22fcfc.zip)・[補助試験の原票](supplemental-replays-0d22fcfc.zip)

上表の主シナリオ件数は端末の再生結果です。実Tkで照合した37件には、画像・スプライト24件、背景操作8件、非前面の入力状態とウィンドウ寸法5件が含まれます。これらを含めると、本家との一致は重複なく2,117件、差異25件、未確認756件です。[ケースIDと原票](main.json)・[画像・スプライトの実Tk観測](../../review05-graphics-original-tk/README.ja.md)

最初の全件再生で676件が一致しました。PRINTKD系89件では共有の `OUTPUTLOG` 全行と状態値を照合しました。CSV数値系41件では元のERB・CSV・設定を照合し、保存済みの本家2走行から、選定出力、引数の評価順、停止位置、診断を確認しました。元の設定で一部の条件に到達しなかったCSV数値系4件は、到達した範囲の観測を追加し、ケース判定を未確認としました。[PRINTKDの原票](../../printkd212-replay/shared-run.json)・[CSV数値の原票](../../csvnum-original-results/index.json)

同じ実行物で、保存済みの本家原票を新たに結び付けた154件を再生しました。対象はFIND系64件、MATCHARRAY系36件、MONEY系24件、CSVTEMPLATEINVOKE系30件です。全件再生と同じ条件キーを確認し、154件の判定を追加しました。[両OSの追試原票](main-followup-f40bb2d9-154.zip)

候補 `5422d81f` では、複合代入24件を追加しました。正常終了の20件では `OUTPUTLOG` 全体を、ゼロ除数で停止する4件では停止前の出力、停止位置、診断本文を照合しました。[複合代入の原票](../../compound-248-original-historical/index.json)・[ゼロ除数の原票](../../compound-248-zero-original-historical/index.json)

さらに、同じERB・設定ファイルに結び付くUCUNIT系16件を両OSで照合しました。到達して出力された状態マーカーを比較しています。[本家原票](../../ucunit-gate-charatu-original-historical/index.json)・[両OSの追試原票](main-ucunit-replays-5422d81f.zip)

保存済み原票の出力を精査し、19件で表示の折り返しに該当する隣接行を特定しました。GETSTYLEの1件では、同じERBがデバッグ出力と通常出力へ記録する変数値を照合しました。両OSで再生した20件は観測範囲で一致しました。デバッグ窓の原票しかない7件は、通常起動の比較を未確認として理由を記録しました。[原票の対応](main-output-observation-bindings-5422d81f.json)・[両OSの追試原票](main-output-replays-5422d81f.zip)

さらに5件を論理ログで照合しました。文字変換、空白、U+000D、図形の論理表現とHTML取得結果を確認しました。物理的な中央揃えや図形の描画には別の観測が必要です。[選んだ観測点](main-logical-output-bindings-5422d81f.json)・[両OSの追試原票](main-logical-output-replays-5422d81f.zip)

SAVETEXTの2件では、元の実行条件にあった衝突用ディレクトリーを再生時に作成するよう修正しました。両OSで戻り値0、引数評価4回、RESULTSの保持が本家と一致しました。[本家の入力と原票](../../mixed-text-array-original-historical/index.json)・[修正後の再生原票](main-savetext-collision-replays-5422d81f.zip)

共有実行の保存ログから、VARSET・CVARSET系20件、HTML文字列操作20件、育成処理18件、引数評価と照会4件の観測を結び付けました。HTML文字列操作と育成処理は、本家の通常・デバッグ起動で保存ログと原バイトが一致しました。両OSのPyEmueraは、62件・100条件で対象ケースの記録値と順序に一致しました。本家の自然終了はこの観測の範囲外です。[元の条件とログ](main-shared-output-bindings-5422d81f.json)・[両OSの追試原票](main-shared-output-replays-5422d81f.zip)

キャラクター一覧表示の15件では、元の8 CSVを使う既存の共有実行を既定の再生条件に結び付けました。同じ実行をすでに採取した両OSのログが本家と原バイトで一致しているため、その原票を再利用して各ケースの開始・終了マーカーと表示行を照合しました。[CSVと原票の参照](main-printlist-original-csv-bindings-5422d81f.json)・[ケース別の照合結果](main-printlist-original-csv-replays-5422d81f.zip)

可変引数の33件と増減演算子の6件を追加しました。可変引数の正常系12件は両OSの保存済み実行を使い、引数の評価順、戻り値と状態を確認しました。停止する21件では、本家の通常起動とデバッグ起動を個別に観測し、両OSの候補で停止前マーカーの全列、停止位置と診断理由が一致しました。増減演算子は元の条件に対応する6件を両OSで照合しました。[原票の対応](main-variadic261-native-bindings-5422d81f.json)・[正常系原票](main-variadic261-values-replays-5422d81f.zip)・[停止と増減演算子の原票](main-variadic261-stops-replays-5422d81f.zip)

候補 `d1ee5355` の全件再生は1,013件で一致しました。続いて、`PRINTDWEMPTY01` と `PRINTDWSPACE01` の再生に、元のERB・設定と1回のEnterを使いました。解除後のマーカーまで含めた `OUTPUTLOG` 全体が、両OSで本家原票と原バイトで一致しました。[2件の再生原票](main-printdw-replays-d1ee5355.zip)・[両OSの出力ログ](main-printdw-outputlogs-d1ee5355.zip)

共有実行の原票を使った追補で215件を追加しました。本家の通常起動と対象条件のデバッグ起動で、入力に対応する保存ログを再現しました。PyEmueraの保存済み両OSログを用い、ケースごとに出力・戻り値・状態・評価順の観測行を照合しました。対象は式の値、複合演算、ボタンの出力、表示・CSV・設定の照会、文字変換およびデータ表示です。[181件の原票参照](main-original-observation-recomparison-d1ee5355-bindings.json)・[23件の原票参照](main-original-observation-recomparison-23-d1ee5355-bindings.json)・[11件の原票参照](main-original-observation-recomparison-11-d1ee5355-bindings.json)

同じ手順で92件を追加しました。文字列比較の `>=` と `<=` は、それぞれの専用入力と共有演算子入力の両方で、戻り値と副作用の順序を照合しました。文字列・配列の検索、セーブ済みキャラクターの照会、表示設定の照会、呼び出しとスキップ状態にも固定の観測点を設けました。[92件の原票参照](main-original-observation-recomparison-92-d1ee5355-bindings.json)

さらに121件を本家の保存済み出力に結び付けました。代入・整数演算・ビット演算、保存と読み込み、状態遷移、スキップ、CP932の文字列長、文字列の切り出しなどが対象です。AWAITは再開後の出力を比較しており、待ち時間は計測していません。[121件の原票参照](main-original-observation-recomparison-121-d1ee5355-bindings.json)

追加の101件では、両OSの保存済み実行を本家の出力と照合しました。整数・ビット演算、引数の評価順、キャラクターの保存と読み込み、文字や画像の照会などを含みます。画像関連ケースではERBが記録した戻り値・状態・取得画素を照合しました。GUIの見た目やタイマーの進行は比較範囲外です。[101件の原票参照](main-original-observation-recomparison-101-d1ee5355-bindings.json)

候補 `19383182` では、引数境界8件とTRYLISTの14件を追加しました。保存済みの本家ログと入力・設定を照合し、WindowsとLinuxの通常・デバッグ起動計44条件で、対象処理後の状態、到達点、記録された評価順を比較しました。22件とも観測範囲で一致しました。[両OSの照合結果](main-argbound246-trylist-19383182.zip)

同じ候補で、さらに47件・各OSで73通りのケースと実行条件の組み合わせが、観測範囲内で一致しました。実行条件が同一のものは同じ実測を参照します。BAR・HTMLの引数検査、SAVENOSの保存値、呼出しとループの境界、画像生成やフォントスタイルの戻り値を照合しました。診断がある17件の内訳は、停止行を記録した16件と、行番号のないスクリプト終端の診断1件です。[本家の保存入力とログ](../../paired-launch-replays-20261127/index.json) · [BAR・HTML・SAVENOSの起動原票](../../barhtml-savenos-original-conditions/index.json) · [両OSの比較票](main-archived-conditions-19383182.zip)

DISPLAYLINESの20件は、元のERBファイル名を復元し、両OSで共有入力をそれぞれ1回再生しました。14件で `OUTPUTLOG` のケース内の表示履歴と状態が一致し、終端のDRAWLINEFORMの1件では停止前の出力・停止位置・診断理由が一致しました。13・14・15・17・18番は `LINECOUNT` と記録した変数の値が一致しましたが、表示行の差の原因が未確定のため、5件の判定は未確認です。[本家の保存入力と表示履歴](../../shared-original-launches/index.json) · [両OSの比較票](main-displaylines202-19383182.zip)

同じ5件を実Tkで追加観測すると、Windowsの表示行は保存済みの本家と完全に一致しました。Linuxでは代替フォントの実測幅が、観測された区切り線の長さと折り返し位置を説明しています。端末再生の5件は引き続き未確認です。[実Tkでの比較とフォント計測](../../review05-displaylines-tk/README.ja.md)

GCLEARの式形式・命令形式とGQUERY230の計3件は、元のERBファイル名と設定で再生し、両OSで本家の診断と値・評価順を照合しました。画像操作・スプライトを含む実Tkの計27件は、GUI条件の観測として参照できます。[端末の比較票](main-graphics-cli-19383182.zip)・[実Tkの比較票と原ログ](../../review05-graphics-original-tk/README.ja.md)

`ENCODETOUNI` の式・命令形式、入力待ちまでに式の値と完了マーカーを出すケース、`PRINT_PALAM` の計9件を候補 `7c93d0a3` で両OSから再生しました。既存の両OSログを使って、警告から完了マーカーまでの全文が本家原票と一致した6件も登録しました。[端末再生の比較票](main-displays-and-scalars-7c93d0a3.zip) · [保存済み警告ログの照合](main-warning-log-sha-confirmation-d1ee5355.zip) · [実Tkの比較票](../../review05-display-and-scalar-stops/README.ja.md)

宣言の読み込みで停止する13件は、本家の警告位置と理由、読み込みの停止を照合しました。`REF` の3件は `7c93d0a3` で再実行し、表示された宣言と終了通知も照合しました。残る10件は両OSに残る `d1ee5355` の標準出力と標準エラーをSHA-256で照合して使用しました。[REFの比較票](main-ref-load-stops-7c93d0a3.zip) · [保存済みの宣言エラーの比較票](main-declaration-load-stops-d1ee5355.zip)

`ADDSPCHARA` の18件は、本家の通常起動とデバッグ起動で同じ保存ログを得ました。両OSに残る `d1ee5355` のログからケースごとの状態と戻り値を照合しました。O14では、本家で折り返された表示2行をつなぎ、空白を保って比較しました。[比較票](main-addspchara215-d1ee5355.zip) · [ログと本家の観測記録](main-addspchara215-d1ee5355-readbacks.zip)

`PRINTDATA` 系の52件は、両OSに残る `d1ee5355` の出力から、処理順・状態・停止位置と診断を照合しました。待機付きの7件は、保存記録にあるEnter 1回を候補 `7c93d0a3` で再生し、解除後の状態と完了マーカーをゲーム内ログで照合しました。待機時間の測定は含みません。[保存済み52件の比較票](main-printdata-d1ee5355.zip) · [保存ログ](main-printdata-d1ee5355-readbacks.zip) · [待機付き7件の比較票](main-printdata-wait-7c93d0a3.zip) · [待機解除後のログ](main-printdata-wait-7c93d0a3-readbacks.zip)

MATH254の19件では、両OSの保存済み出力から数値、評価順、状態、または診断停止を照合しました。GETCONFIG・GETCONFIGS・STRJOINの停止12件では、現行の候補で診断までの評価順と変数値を本家記録に照合しました。[MATH254比較票](main-math254-d1ee5355.zip) · [保存出力](main-math254-d1ee5355-readbacks.zip) · [停止時の観測方法](stopped-state/README.ja.md) · [両OSの比較票](main-stopped-slots-adapter-7c93d0a3.zip) · [停止時の取得原票](main-stopped-slots-adapter-7c93d0a3-readbacks.zip)

実行物のSHA-256はケースの原票ごとに参照できます。未確認の理由には、本家原票の不足、入力や起動モードの不一致、出力差を比較するための条件不足があります。固定222件の補完調査では、実GUI、実時計、停止前の副作用などの個別手順と原票も使います。

`REFCOMMAND210` の10件では、最後まで進む対照2件と診断で停止する8件を照合しました。さらにループ、Unicode、自己コピー、キャラクター配列の検索、部分文字列の境界、テキストファイルの読み込みの14件では、保存済みの `OUTPUTLOG` 全体を比較しました。本家の検証用プロセスはログの取得後に終了させました。[REF命令の比較票](main-refcommand210-d1ee5355.zip) · [境界条件の比較票](main-boundary-logs-d1ee5355.zip) · [境界条件の本家原ログ](main-boundary-logs-native-v24.zip)

本家とPyEmueraに残る記録を使って、さらに39件を照合しました。11件では入力より前に起きる診断停止までの出力全行、停止位置、理由が一致しました。28件では入力待ちより前に保存されたログ全体が一致しました。入力待ち以降の処理とプロセス終了は、このログで確認できる範囲に含まれません。復元したファイル名で本家を起動した20条件では、保存ログを原バイトで再現しました。[診断停止の比較票](main-paired42-stops-d1ee5355.zip) · [入力前のログの比較票](main-paired42-before-input-d1ee5355.zip) · [復元したファイル名での本家ログ](main-paired42-native-aliases.zip)

候補 `33617cad` を使い、両OSで3本の互換性再生を行いました。Windowsで一時ファイルの共有エラーやタイムアウトが起きた30件だけを直列で再試行しました。全件の条件キー、参照した本家原票、観測点ごとの判定が両OSで一致しました。主シナリオの未確認1,064件には、本家原票がそろっていない条件などが残っています。[両OSの照合条件と集計](review05-33617cad-playlist-summary.json)・[ケース別比較票](review05-33617cad-playlist-receipts.zip)

保存済みの本家ログをもとに、代入演算子43件を候補 `d2b51eeb` で両OSから照合しました。22件は既存の再生条件を使い、21件は元のERB・ERH名を復元しました。33件で観測範囲内の一致を確認しました。残る10件は停止位置が一致し、停止理由の文言または起動時の警告文が異なりました。正常終了した9件は、両者の保存ログ全文を照合しました。[本家の原票と元入力](../../operator264-265-historical/index.json)・[両OSの比較と保存出力](operators264-265-d2b51eeb.zip)

修正版 `0d22fcfc` で同じ43件を両OSから再生し、停止位置・診断文を含め全件が観測範囲で一致しました。修正前に診断文が異なった10件は、3.1.0のWindows実行でも本家との差を確認しています。[修正版の原票](operators264-265-0d22fcfc.zip)・[3.1.0との照合](operators264-265-release310-version-check.json)

文字列処理43件は、元の入力が同じことを確認して保存済みの本家ログと候補 `d1ee5355` の両OS原票を照合しました。37件で評価順と処理前後の状態、6件で停止前の状態、停止位置、診断理由が一致しました。[文字列処理のケース別照合](main-string-retained43-d1ee5355.zip)

代入式の追加14件は、候補 `0d22fcfc` で両OSから元の条件を再生し、停止前のマーカーとその順序、停止位置、診断理由が一致しました。[追加14件のケース別照合](operator263-0d22fcfc.zip)

候補 `0d22fcfc` で主シナリオ2,898件を通し再生し、両OSで条件キーと観測点ごとの判定が一致しました。同じ測定の保存ストリームから追加22件を照合し、CSVで未定義のキャラクターを参照する場合の引数評価と停止、Unicode文字、SELECTCASEの分岐、表示バッファの戻り値を確認しました。[通し再生の比較票](main-replays-0d22fcfc.zip)・[追加22件の比較票](main-retained-22-0d22fcfc.zip)・[追加22件の原票と出典](main-retained-22-streams-0d22fcfc.zip)

別のUnicode関連8件では、本家を元の入力で実行し、既存の保存ログと8件すべてで原バイトが一致しました。候補 `0d22fcfc` では6件で観測範囲内の一致、空文字の `UNICODEBYTE` 2件で診断表示の差を確認しました。修正版 `657d600e` は両OSで、2件とも停止前の状態・停止行・例外名・文言・パラメーター名が一致しました。[8件の再観測と修正前の比較](main-ucunit8-original-0d22fcfc.zip)・[修正後の2件](main-unicodebyte2-657d600e.zip)

CSV系58件は、元のERBとCSVのファイル名を復元した条件で両OSから再生しました。33件が一致しました。24件で端末のログ保存通知に空白の差があり、1件で本家の保存ログに33箇所の折り返しがありました。全58件で索引が指すスクリプト出力、停止する54件で停止位置と診断理由が一致しました。出力全体の判定では差を残しています。[両OSの比較票と出力](main-csv-restored58-0d22fcfc.zip)・[元のファイル名と本家原票の対応](main-csv-restored58-sources.zip)

修正版 `657d600e` で影響範囲の23件・29条件を両OSから再生しました。観測点ごとの比較結果は両OSで一致しました。ケース単位では観測範囲内で一致が20件、本家側の観測が不足する条件を含む未確認が3件です。[ケース別の両OS比較票](main-unicodebyte-affected23-657d600e.zip)

CSVの表示差25件について、同じ候補のWindows版を `--ambiguous-width 2` で再生すると、ログ保存通知が異なった24件の出力が本家と一致しました。本家の保存ログが折り返される1件には差が残りました。既定の再生条件では25件とも表示差が残ります。

ログ保存通知をERBから読み戻す派生試験では、本家とWindows・LinuxのPyEmueraで文字列、空白の検索結果、後続の分岐が一致しました。[読み戻しの実測](csv-notice-readback-b786d4dd/README.ja.md)

同じ候補の製品正式回帰4,248件では、Windowsで4,237件合格・11件スキップ、Linuxで4,222件合格・26件スキップでした。失敗・エラーは両OSとも0件です。両OSの通常実行でスキップされた1件は、Windows上で本家ウィンドウを使う検査を有効にして単独実行し、合格しました。[回帰ID別の結果と実行条件](../../version-comparison-3.2.0/review05-657d600e-formal/summary.json)

JUMP・JUMPFORM・GOTOFORM・TRYCCALLの停止ケース6件は、本家の原票にある `SEARCHBOUND01.ERB` を復元し、元と同じ内容・設定を両OSで実行しました。評価順、停止直前の値、停止ファイル名・行、診断理由が6件とも本家と一致しました。保存通知と本家の自然終了はこの比較の観測範囲外です。[両OSの原票](main-boundary242-restored6-657d600e.zip)・[復元前の比較条件](main-boundary242-restored6-previous-contracts.jsonl)

CSVの保存ログが折り返される1件は、同じ入力のWindows参照GUIで本家のログと原バイトが一致しました。Linuxの実Tkでは代替フォントが選ばれ、折り返し位置に差がありました。両環境の生ログ、文字幅、行の対応を収録しました。[CSVの実GUI比較](csv-outputlog-tk-657d600e/README.ja.md)

背景操作8件を本家と同じ入力で両OSの実Tkから実行し、保存した `OUTPUTLOG` がすべて本家と原バイトで一致しました。描画5件の状態行も両OSで一致しました。Windowsでは全表示行が一致し、Linuxでは折り返し位置と、描画幅を埋める区切り線の文字数に差がありました。実Tkの計測応答と生ログを収録しています。[背景操作と描画の比較](../../review05-uiquery-display-original-tk/README.ja.md)

通常の参照GUI起動で、非前面のキー・ウィンドウ状態3件とウィンドウ寸法2件を再生しました。本家と同じ760×461ピクセルの描画領域で、5件すべての保存ログが両OSとも原バイト一致しました。[キー状態と描画領域の比較](../../review05-passive-input-viewport-tk/README.ja.md)

画像ファイル操作6件、存在しない描画先の処理8件、引数や対象の異常で停止する6件を、候補 `657d600e` で両OSから再生しました。元のERB・設定・必要なBMPと本家ログを照合し、14件では保存原票どおりのERBファイル名を復元しています。20件で記録された戻り値、評価順、寸法・画素、または停止位置と診断が一致しました。`SPRITEANIMEADDFRAME` の停止は、PyEmueraのログ保存警告に続く本家と同じ位置・例外文を比較しています。GUIの外観と保存画像ファイル全体の原バイトはこの比較の範囲外です。[両OSの全出力とケース別照合](main-graphics232-234-original20-657d600e.zip)

変数の次元照会8件とデクリメントの停止7件は、元のERB・ERH・設定を使い、候補 `657d600e` で両OSから照合しました。保存済みの本家ログが折り返された箇所では、記録した隣接行を連結して値を比較しました。[15件の両OS原票](main-original-varsize-opdec15-657d600e.zip)

負の次元を指定する `VARSIZE` 2件は、候補 `657d600e` で評価順・停止行・例外文が一致し、診断表示の種類に差がありました。候補 `47369ca5` では、本家と同じ「予期しないエラー」の表示まで両OSで一致しました。イベント宣言10件も同候補で再生し、原票どおりの単一ERBを復元すると両OSの `OUTPUTLOG` が本家と原バイトで一致しました。[12件の両OS原票](main-original-varsize-event12-47369ca5.zip)

候補 `47369ca5` では、未定義スプライト9件を通常・デバッグ起動で照合し、両OSの `OUTPUTLOG` が本家と原バイトで一致しました。凍結レシピには空の `CSV` を暗黙または明示で作成するデバッグ起動が各2条件あり、展開先と内容が同じため同じ実行原票を参照します。デバッグ起動の本家は `DONE` までを採取し、自然終了は未観測です。`TRYFORM` 10件では、正常系7件の保存ログ全文と、停止系3件の評価順・停止行・ゼロ除算の診断が一致しました。停止系の比較では、各エンジンのログ保存通知を照合範囲から外しています。[本家デバッグ原票](native-spriteabsent-debug9.zip)・[19件の両OS原票](main-spriteabsent-tryform19-47369ca5.zip)

保存変数の宣言11件は `CSV/_fixed.config` の配置を復元し、候補 `05db879c` で両OSから照合しました。ヘッダー7件は警告の位置・理由と読み込み中止、ローカル宣言4件は警告・宣言行・本体実行前の中止が本家と一致しました。別条件の2件では「解釈不可能な行があっても実行する」を有効にし、不正な宣言をスキップした後の `OUTPUTLOG` が本家・Windows・Linuxで原バイト一致しました。自動保存ログの出力先や操作案内は照合範囲外です。[宣言11件の両OS原票](main-persistence-guards11-05db879c.zip)・[互換オプション有効時の原票](persistence-allow-invalid2-05db879c.zip)

- [主シナリオの記録とSHA-256](main.json)・[ケース別の両OS原票](main-replays-d1ee5355.zip)
- [補助試験の記録とSHA-256](supplemental.json)・[モード別の両OS原票](supplemental-replays-d1ee5355.zip)
- [構文の記録](../syntax-diagnostics-review05/README.ja.md)

```console
python -B tools/replay_survey.py main --engine /path/to/PyEmuera.pyz --output main-replay
python -B tools/replay_survey.py supplemental --engine /path/to/PyEmuera.pyz --output supplemental-replay
```
