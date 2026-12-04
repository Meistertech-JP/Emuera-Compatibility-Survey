# 演算子の呼出時診断と非アクティブ時のキー / Operator diagnostics and inactive keys

未呼出だった5件は、本体を変えず、[保存済みの観測式修正版](../opretry267-historical/index.json) に呼出と前後の観測を追加しました。型エラー3件と三項式2件は、本家と同じ理由で23行目が拒否され、呼出後のマーカーが出ませんでした。旧試行の判定は維持しています。各フォルダーに派生fixture、出力、比較値を収録しています。

[CLASSIC243](classic243-inactive/native.json) の7件は元のfixtureで、Windowsの非アクティブなクラシックコンソールとLinuxの非アクティブなTkを比較しました。2地点のISACTIVE、キー判定6条件、引数評価回数、RESULT、完了が本家の保存値と一致しました。キー送信なし。寸法の比較は別条件です。

The five formerly uncalled cases have additional fixtures that invoke the unchanged bodies. The saved successor's corrected observer is retained. The pre-call state and diagnostic reason and position matched, and the post-call marker was absent. The original results retain their verdicts.

For CLASSIC243, Windows classic conhost and Linux Tk matched all nine selected Native markers under inactive focus using the original fixture and no key injection. These include six key readings and two ISACTIVE points. Window dimensions are outside this comparison.
