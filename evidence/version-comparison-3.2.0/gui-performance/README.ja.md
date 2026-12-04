# PyEmuera 3.2.0の参照GUI高速化

[English](README.md)

参照GUIの描画を改善した3.2.0候補について、Windows 10・CPython 3.12.10で4種類の再生リストを実行した。対象と実行物のSHA-256は[集計](summary.json)に記載した。従来の比較と追試は[3.1.0と3.2.0候補の版間比較](../README.ja.md)から参照できる。

東方スペル紀行 v0.2.0-alpha2の固定経路で、同梱Prototypeとこの候補を各3回ずつ交互に計測した。会話1/8から2/8までの中央値は0.996秒と0.318秒、通常射撃の確定から第2ターンのコマンド欄までの中央値は4.233秒と3.035秒だった。前回資料のPrototypeでは戦闘中央値2.7165秒を記録している。計測条件、座標と表示の照合範囲、試行ごとの時間幅は[各試行のJSON](paired-measurements.json)にある。内部処理の累計は[診断時の内訳](diagnostic-profile.json)を参照。

実戦闘の同一経路では、11件のマウス入力結果と5つの待機時点の状態が両GUIで一致した。候補の実窓でマスタースパークと氷弾、左クリックで演出を飛ばした後の進行も確認した。[ゲーム状態と画面の記録](battle-acceptance.json)・[オフライン閲覧](../../../docs/survey-browser.html)

## 再生リスト

- [主シナリオ](main.jsonl)・[入力条件単位の比較結果と出力のハッシュ](main-runs.jsonl)
- [正式回帰](regression.jsonl)
- [別枠の構文](syntax.jsonl)・[標準出力、診断、ログのZIP](syntax-captures.zip)
- [補助項目の実行モード](supplemental.jsonl)

主シナリオの途中でプロセスが終了したため、終了まで記録された条件のバイト列を照合し、未完了の条件を同じ実行物で補った。[継続の記録](main-resume.json)

正式回帰の初回は4,091 PASS・8 SKIP・2 ERROR。隔離デスクトップの環境からComSpecを渡していなかったため、バッチ試験の2件でcmd.exeの起動前にERRORが生じた。標準のComSpecを戻し、同じ製品・ソースと同じ2 IDを単独実行したところ、両方ともPASSした。[バッチ試験の追試](formal-followup.json)
