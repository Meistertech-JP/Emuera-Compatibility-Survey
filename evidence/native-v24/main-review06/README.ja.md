# 主シナリオの追加照合

[English](README.md)

Emuera 1.824+v24を基準に、review-05の主シナリオで未確認だった684件を追跡します。元の2,898ケース、条件キー、比較結果は保全しています。[元の再生記録](../playlist-replays-review05/README.ja.md)

`cases.jsonl` にはID、元の未確認理由、両OSの再比較、条件別の実測値、別経路の観測を記録しています。条件の一部に差があるときは、同じケースの他の観測が不足していても、該当条件と差を記録します。診断メッセージの差は、停止位置や原因が一致していても原文を追跡できます。[ケース別記録](cases.jsonl)・[集計と照合のSHA-256](summary.json)

端末の再比較には、両OSで保存した実行ストリームを利用しています。本家観測は実測した入力と条件に結び付けています。実GUI、実時計、テキスト保存形式、観測コードを補った入力で得た値は、条件の違いを明記します。Linuxの字体差は、搭載フォントと表示幅の実測から説明できる箇所だけに適用しています。

追加観測のZIPには、本家の保存出力、条件キー、元のファイルのSHA-256、両OSの比較原票への参照を収録しています。元のスクリプトで取得した出力は、全保存行または停止位置・診断理由・停止前出力を照合しました。別経路で `QUIT` 直前に `OUTPUTLOG` を追加した場合は、挿入位置と変更前後のファイルのSHA-256を記録しています。入力を送った場合は、隔離デスクトップ上の検証プロセスが所有する入力欄だけに元の入力列を送信し、送信した値と対象処理後の出力を記録しています。[追加の本家観測と比較原票](native-unattended-followup.zip)

Surveyのルートからケースを照会できます。命令リファレンスでは、主シナリオの結果欄から「本家を基準にした両OSの再生結果」を開きます。

```sh
python -B -X utf8 tools/replay_survey.py main --mode evidence --case UIQUERY237_mousex_expr_normal
```

[収録した実測の原票](alternate-captures.zip)・[再比較の実行記録](recomparison.zip)・[独立して生成できる命令リファレンス](../../../docs/survey-browser.html)

マウス座標4件は、本家の座標採取に使った派生ERB 2点と、両エンジンで座標と RESULT を再照合する手順を収録しています。[マウス座標の再現手順](pointer-replay/README.ja.md)

破損したテキスト形式の `global.sav` では、本家と同じ原バイトを両OSに投入し、エラーまでに反映された変数と後続処理を照合しました。JSON形式での破損条件は別の記録として保全しています。[テキストセーブの比較原票](native-text-global-followup.zip)

`SWAP` の型・添字の評価順序と、修正したコマンドの停止診断は、修正後の実行物を使った両OSの原票で確認できます。`IFCHAIN269` は欠落したヘッダーを復元し、保存済みの本家ログを再現しました。旧条件の結果と追加計測のエンジンSHA-256は、ケースの詳細にそれぞれ表示します。[コマンドの追加照合](corrected-command-observations.zip)

末尾に待機用 `INPUT` があるケースでは、対象処理が済んだ地点の出力を本家から取得し、その境界まで照合しました。時間制限付き入力は、両OSの実GUIで結果と既定値評価の副作用を比較しました。[末尾入力前の照合](native-before-terminal-input.zip)・[ループと配列の照合](native-loop-array-followup.zip)・[時間制限付き入力の照合](native-timed-tk-followup.zip)

数値の時間制限付き入力に空欄を送ると、本家・両OSの参照GUIとも期限まで待ち、既定値で再開しました。[空欄入力の照合](native-timed-empty-integer-followup.zip)

読み取り専用のセーブを `DELDATA` で削除できなかった後、別プロセスで `CHKDATA` を実行しました。テキスト形式では、本家・両OSともスロットが残り、破損判定と理由が一致しました。JSON形式でも、削除失敗後に破損スロットが見えることを確認しました。[削除失敗と再起動後の照合](read-only-delete-followup.zip)

グローバルセーブの書き戻しと、欠損・負のスロット番号・ディレクトリとの衝突を照合しました。各条件の原票にはWindowsとLinuxそれぞれのエンジンを記録しています。[保存と停止の照合](save-state-04-observations.zip)

非アクティブ時のキー照会は元の条件に一致する原票を両OS分照合しました。`COLOR_FROMRGB` は範囲外の第2引数で止まり、第3引数の評価前に停止することを確認しました。`AWAIT` は実時計と継続マーカーを確認し、0 msの対照との差も記録しました。[非アクティブ時のキー照会](classic243-inactive-exact-receipts-review06.zip)・[色引数の評価順序](color-argument-order-followup.zip)・[AWAITの計測](await-clock-followup.zip)

キャラクター照会、無効な基数での `CONVERT`、64ビット整数の最小値に対する `ABS` は、条件ごとに本家の診断位置、理由、停止までの出力を照合しました。[キャラクター操作と式の停止](character-expression-stops-followup.zip)

`LOADCHARA` は保存先の違いを分けて記録し、二つのファイル型異常で停止位置と診断を本家・両OSで照合しました。`PICKUPCHARA` とUnicode観測器は、後続処理に達した条件と診断停止を個別に記録しています。HTMLのタグ除去とラベルの分岐は末尾の待機前までを照合しました。[状態の読み戻し](native-state-readback-followup.zip)・[HTML変換とラベル](native-html-and-label-followup.zip)

代入・交換・増減の停止条件は、診断に加えて、停止後の選択変数と評価順を照合しました。キャラクター保存と別プロセスからの復元では、保存バイトに差がある条件でも、本家で読み込んだ際の選択フィールドを比較しています。[停止後の状態](stopped-state-04-observations.zip)・[キャラクター保存と復元](persist-savechara-05-observations.zip)

待機中の非空入力を履歴に記録する修正後、待機と表示の8条件を再照合しました。本家の入力値と実行原票に基づき、対象マーカーまでの表示履歴が両OSで一致しました。範囲検索、ループの条件評価、`THROW`、空文字の `UNICODEBYTE`、単一選択の `DATALIST` も条件別に照合しました。[待機入力の再照合](wait-original-after-repair.zip)・[ループと範囲検索](loop-and-range-followup.zip)・[停止診断とDATALIST](stop-and-datalist-followup.zip)

`UPCHECK` の元の5条件で、更新対象、配列境界、`SKIPDISP` の効果を確認しました。名称置換は末尾入力の前まで、文字幅の変換4件は実行前の診断を照合しました。`TWAIT 0,1` は次のERB文へ進まない待機とAPIの終了要求を両OSで確認しました。[UPCHECKと名称置換](upcheck-and-rename-followup.zip)・[文字幅変換の診断](methodstyle-width-check-06-observations.zip)・[強制待機](twait-zero-suspension-followup.zip)

通常モードとデバッグモードの `ASSERT`、通常モードでのデバッグ出力、入力前の `OUTPUTLOG` に保存される履歴を照合しました。CSVの4件は命令形式と式形式の両方で、未定義キャラクターを参照して停止するまでの戻り値と引数評価の副作用を確認しました。[デバッグとログの観測](disabled-debug-and-log-followup.zip)・[CSVの省略可能引数](csv-optional-original-stops.zip)

実GUIでは整数入力のやり直し、文字列の動的既定値、クライアント領域の取得を照合しました。待機付き表示は条件ごとの記録を保持し、未確認条件が残るケースを明記しています。ヘッダー宣言は非バイナリ設定の警告2行と、バイナリ設定の値の復元を確認しました。[Tkの入力観測](line-input-tk-06-observations.zip)・[クライアント領域](classic243-dimension-scoped.zip)・[待機付き表示](printwait-siblings-06-observations.zip)・[ヘッダーの診断](decl28-header-diagnostics-06-observations.zip)

EnterなしでのWAITANYKEY解除、500msの強制待機、待機後にゼロ除算で停止する表示2件を照合しました。保存、停止時の変数、デバッグウィンドウ、ログ出力失敗時に既存ファイルが保たれることも記録しています。RANDの不正引数4件では停止前の乱数状態625要素を照合しました。[キーと時間待機](key-and-timed-wait-followup.zip)・[待機付き表示と停止診断](printwait-c15-and-printw01-06-observations.zip)・[表示・保存・停止](compact-native-observations-06.zip)・[デバッグウィンドウ](debugclear-tk-followup.zip)・[ログ出力失敗](skip-and-collision-followup.zip)・[RANDの状態](rand-live-state-platform-complete.zip)

クライアント領域の5件では、760×461の実キャンバスを使ったWindows・LinuxのTkのログを照合しました。キー照会6件では、フォーカスがないときの戻り値・引数の評価・RESULTを確認しました。RANDの上限値2件では、元のデバッグ起動条件で結果の格納先と、実行前後の乱数状態625要素を照合しました。[クライアント領域](fontclient-clientdim-06-observations.zip)・[非アクティブ時のキー照会](uiquery237-inactive-tk-25de20c-observations.zip)・[RANDの上限値](rand-maxvalue-platform-result.md)

アクティブ時のキー照会では、フォーカスの遷移、引数の評価、状態の保持を照合しました。長押しでは両OSでShift+Aの押下と解放を確認しました。[フォーカスと長押し](active-warm-06-observations.zip)・[WindowsのRAND診断と保存状態](rand-live-windows-stop-readback.zip)

時間制限付きの数値入力では、元のERBと入力テープを分けて復元しました。本家と両OSの実TkでABCが拒否され、次の7が受理されました。残り時間の表示は実測値を保持しています。[時間制限付き入力の復元](tinput-recovered-06-observations.zip)
