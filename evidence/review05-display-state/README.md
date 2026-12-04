# Display-state readback

The default compatibility replay ran the saved DISPLAYSTATE01 fixture once per OS. All 15 cases
matched their selected before and after lines from the Native log. The complete OUTPUTLOG on each
OS matched the saved Native log byte for byte. The five command cases in this directory are
projections of those shared runs. They cover the values read by the ERB program and the completion
marker. The Native log does not establish natural process exit or screen rendering.

## 表示状態の読み戻し

保存済みのDISPLAYSTATE01を各OSで1回実行し、15件の設定変更前後の値を本家ログと照合しました。
両OSとも、OUTPUTLOGの全バイトが本家と一致しました。ここに収録した5件は、その共通実行から
各命令が変えた状態を取り出したものです。ERBから取得した値と完了行が対象です。
本家の自然終了と画面の描画は、このログでは確認していません。
