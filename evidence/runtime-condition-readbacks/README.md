# 元の実行条件の照合

[English](#original-runtime-condition-readbacks)

調査に保存された本家Emueraの観測を、元のERB・ERH・CSV・設定から実行したPyEmuera 3.0.0および3.1.0開発版と照合した記録です。ブラウザーのシナリオから、ケース別の実行記録、保存原票、再実行ストリームに進めます。

背景・画像関連では戻り値・状態・停止／継続を観測しました。画面の見た目、操作、未観測の本家終了状態は個別記録の範囲に従います。保存・読み込みの結果は同一プロセスの経路に限ります。歴史的な判定は維持しています。

展開先のルートで以下を実行すると、ケースID・判定・リンク先・サイズ・SHA-256を保存済み資料から照合します。このコマンドはエンジンを起動しません。

```sh
python evidence/runtime-condition-readbacks/check.py .
```

## Original runtime condition readbacks

[日本語](#元の実行条件の照合)

These records compare saved Native Emuera observations with PyEmuera 3.0.0 and 3.1.0 development runs using the archived ERB, ERH, CSV and settings. Each scenario in the browser links to its execution record, archived material and replay streams.

The graphics cases cover return values, state, and continuation or failure. The individual records describe the observation boundaries for appearance, interaction and Native process exits. The save/load results cover one process. Historical verdicts are preserved.

Run the following from the extracted root to verify case IDs, verdicts, references, sizes and SHA-256 using the archived data. This command does not start either engine.

```sh
python evidence/runtime-condition-readbacks/check.py .
```
