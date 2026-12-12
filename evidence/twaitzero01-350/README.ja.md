# TWAITZERO01　時間0の強制待機

[English](README.md) · [主シナリオの補完記録](../native-v24/main-review06/README.ja.md) · [元の観測](../twaitzero-observation-20261117/README.ja.md) · [版別履歴](../../compatibility/case-history.html)

**通常の待機では `TWAIT 0,1` は無入力でもEnterを送っても次の文に進まない。** 本家の保存観測に対し、PyEmuera 3.2.0正式版と3.5.0候補でこの挙動が一致した。3.2.0からの退行は確認されなかった。時間0でも入力を許す `TWAIT 0,0` は空のEnterで次の文に進む。

| 条件 | 本家 Emuera 1.824+v24 の根拠 | 両版の追試で観測したこと |
|---|---|---|
| 0,1・無入力 | [待機前後のログ取得](../native-v24/main-review06/twait-zero-suspension-followup.zip)で直前まで | 各4環境で3.25秒間、後続の印字なし |
| 0,1・42とEnter | [送信約3秒後の画面](../twaitzero-observation-20261117/raw/native-after-input-crop.png)は直前まで | 各4環境で3.25秒間、後続の印字なし |
| 0,0・空Enter | [対照ログ](controls/flag-0/native-outputlog.bin)に後続の印字あり | 各4環境で後続行に進み、終了コード0 |
| 0,1・空Enter | [対照ログ](controls/flag-1/native-outputlog.bin)は直前まで | 各4環境で5秒間、後続の印字なし |

比較したのは待機の直前と直後の目印が現れたかどうか。元の本家無入力試行は記録用にOUTPUTLOGを2行追加した。42とEnterの送信については画面を目視し、入力の消費時刻は判定しない。空Enterは[本家の対照試験](../twaitzero-observation-20261117/controlled-evidence.zip)と同じERB・設定。比較先のCLIは標準入力パイプを使った。待機継続24試行は観測側が停止し、解除8試行は後続行に進んだ。自然終了、待ち時間の精度、スキップ中の処理、任意の入力機器の挙動は比較範囲に含めない。

本家の実装では GameProc/Function/Instraction.Child.cs 641～648行が第2引数の非ゼロを InputType.Void にする。GameView/EmueraConsole.cs 477～487行で正の時間だけタイマーを準備し、853～854行で通常のEnterを受け流す。この条件で自動復帰を求めない根拠はこの分岐と実測の両方にある。

元の different_scoped と端末単独の未確認は履歴として保持した。3.2.0の補完は実行物 190b050f で implementation_fixed と判定した。今回は正式版 091f916d と候補 f6f46e8a を、Windows・LinuxのCPython・PyPyで比較した。[登録記録](../../compatibility/records.jsonl)の TWAITZERO01_ で始まる4条件は元の主ケース1件に関連付けている。REQ0123 の観測であり、主シナリオ2,898件の母数は変わらない。

## 確認と再実行

Surveyルートで次のコマンドを実行すると、保存した本家ログ、画面のSHA、32試行の記録、観測値、対応関係を再照合できる。画面の文字を自動で読み取る処理は含まない。

```text
python -B evidence/twaitzero01-350/verify.py
```

追試する場合は、空の作業フォルダーに [probe.py](probe.py) と [control.py](control.py) をコピーする。無入力の本家ログを含む上表のZIPから twait-fixture.zip を取り出し、対照試験の controlled-evidence.zip と共に同じ場所に置く。各版の PyEmuera.pyz をそれぞれ 3.2.0、3.5.0 サブフォルダーに置く。使用するPythonごとに新しい出力先を指定する。両スクリプトは対象pyzのSHAを検査し、作業用のゲームで実行する。計測開始は直前の目印を検出し、必要な入力を送った時点。起動時間は別に記録する。

```text
python -B -I -S probe.py output
python -B -I -S control.py output
```
