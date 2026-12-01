# 起動票と公開版の比較 / Launch receipts and public build comparisons

凍結原票の本家起動票を7ケース分照合しました。各起動票のERBの実行前後のSHA-256は一致し、収録済みの入力とも一致しました。本家exeは各起動票と同じ保全フォルダーに収録されたものを照合しました。設定は全件で同じ保全フォルダーから回収されています。設定の事前・事後SHA-256が起動票にあるのはMETHODCMD13です。他6件の設定は保存されたファイルのSHA-256です。

公開PyEmuera 3.0.0を、同じERBと回収設定、空のcsvフォルダーを置いた新規ディレクトリで実行しました。6ケースは比較対象の出力行が本家の画面レビューと一致しました。METHODCMD13は本家の画面レビューでDONEまでを確認し、公開版には終了用の入力を別に与えました。PRINTW01はWAITMARKの後でABCと改行を送り、AFTERWAITと次のプロンプトを受信した後に終了用の入力を送りました。本家の自然終了、画面描画と標準出力の原バイト一致は、この比較の観測範囲外です。

[起動票の照合と公開版の観測](pilot-native-receipt-readback.json) · [既存の設定索引](index.json)

The original Native launch receipts for seven cases bind the archived ERB bytes to matching hashes before and after execution. Each archived Native executable was checked in the corresponding run directory. The configuration in each record comes from that archived run directory. METHODCMD13 also has configuration hashes in the original receipt before and after launch. For the other six, the digest identifies the archived configuration file.

PyEmuera 3.0.0 ran in fresh directories with the same ERB, recovered configuration and an empty csv directory. For six cases, the selected output lines match the original Native display review. The Native METHODCMD13 review ends at DONE. The public run supplied a separate value to exit. For PRINTW01, the public run received WAITMARK before it sent ABC and a newline, and received AFTERWAIT and the next prompt before sending the final input. Natural Native exit and byte equality between GUI rendering and standard output are outside this comparison.

[Receipt checks and public runs](pilot-native-receipt-readback.json) · [Existing configuration index](index.json)
