# TWAIT 0,1 の保存観測

[English](README.md)

ケース `TWAITZERO01` は、Emuera1824+v24とPyEmuera 3.0.0で `TWAIT 0,1` を実行した際の限定比較です。登録判定は `different_scoped` です。

[ERB](fixture/ERB/TWAITZERO01.ERB) は `BEFORE_TWAIT_ZERO` を表示した後に `TWAIT 0,1` を呼び、復帰後に `AFTER_TWAIT_ZERO` を表示します。本家では隔離された入力欄に `42` を設定し、Enterのkeydown・keyupをpostしました。PyEmueraには `--debug --wait` と[空の入力テープ](fixture/inputs.txt)を指定しました。[設定](fixture/emuera.config)は保存された実行のものです。

本家では、Enterのpost後、probeの3秒待機を経て取得されたと記録された[画面の切り抜き](raw/native-after-input-crop.png)に `BEFORE_TWAIT_ZERO` が表示され、後続の `AFTER_TWAIT_ZERO` は確認されませんでした。ハーネスはその後、対象プロセスの終了処理を行いました。自然終了と終了コードは観測していません。入力が実際に受理・消費された時点やTWAIT内部のどの段階まで進んだかは、画面だけから確定できません。

PyEmueraは [標準出力](raw/pyemuera-stdout.bin) に `BEFORE_TWAIT_ZERO` を表示し、3行目で `E_UNSUPPORTED` として停止しました。[標準エラー](raw/pyemuera-stderr.bin)には、非正の時間で入力が無効なTWAITは永久に待機する旨の診断が記録され、終了コードは1でした。

このケースは負の待機時間、フラグ0、他の正の待機時間、引数の副作用、GUI全体を検証するものではありません。本家側の画面は文字列を表示した領域の切り抜きであり、これだけで入力の受理時点やプロセス終了を証明しません。保存された原比較票と入力イベント記録はこのbundleに含まず、過去の実行環境・実行者の真正性は同梱hashだけでは検証できません。

本家実行体の記録SHA-256は `14cf28c137c6b76396c4d02fcb23ba6a31132301ce1fe0fcbab8c9f1c29d8964`、PyEmuera 3.0.0 pyzは `8a7b3697b97155c4dc994c8349c6756bb0401000d3bbccd8e85ff046e3774b35` です。本家・PyEmueraの実行体は同梱しません。

`manifest.json` には同梱ファイルのサイズとSHA-256を記録しています。これはファイルの整合性確認用であり、過去の実行や配布者の真正性の証明ではありません。

[Emueraの原ライセンス](licenses/Emuera1824-v24-license-original.txt)、[PyEmueraのライセンス](licenses/PyEmuera-3.0.0-LICENSE.txt)、[PyEmueraの第三者表示](licenses/PyEmuera-3.0.0-THIRD-PARTY-NOTICES.md)は元のエンジン配布物に関する表示です。これらだけで画面、ログ、調査用fixtureのすべてに同じ条件が適用されることを意味しません。

## 後続のゼロ秒待機対照

後続試験では待機前後にログを保存し、同じ設定のもとで入力を許可する `TWAIT 0,0` と、入力を無効にする `TWAIT 0,1` を別々に実行しました。ハーネスは各試行で本家の所有ウィンドウにEnterを1回送りました。`0,0` では待機後のマーカーに到達し、`0,1` では送信後5秒の観測区間に到達しませんでした。どちらの本家プロセスもハーネスが終了しました。公開3.0.0と当時の開発候補5ab5は、`0,0` で継続して終了コード0、`0,1` で4行目の `E_UNSUPPORTED` と終了コード1でした。元試行で入力を受理した時点と、本家の自然終了は観測されていません。

[対照のERB・設定・原ログ・比較票](controlled-evidence.zip)。同梱の実行票はプロセスIDを省いた派生票で、ERB・設定・出力14点は保存元と原バイトで一致します。調査ZIPの展開ルートから `python -I -B evidence/case-condition-comparisons/check.py .` で照合できます。

## 本家v24ソースで確認できる待機の条件

`TWAIT` は同じ命令の実行中に、`ReadAnyKey()` で一度設定した要求を `WaitInput(req)` で置き換えます。`ReadAnyKey()` 自体は入力を待つ呼び出しではありません。フラグ1の要求は `InputType.Void` となり、時間0ではタイマーを設定しません。通常のテキスト入力経路では `Void` の要求に対してERBを再開せずに戻ります。

根拠は固定の `Emuera1824+v24.zip` 内の `Emuera/GameProc/Function/Instraction.Child.cs` 637–649行と、`Emuera/GameView/EmueraConsole.cs` 477–508行・843–856行です。これは通常入力とタイマーの経路の確認です。5秒間の実測から待機全体の長さを推定していません。元試行で送信したイベントが処理されたかどうかは画面の保存記録から確定できません。
