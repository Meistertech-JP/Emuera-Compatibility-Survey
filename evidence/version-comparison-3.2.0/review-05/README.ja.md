# PyEmuera 3.2.0 review-05の観測

[English](README.md) · [調査ブラウザー](../../../docs/survey-browser.html) · [再生手順](../../../harness/playlists/README.ja.md)

WindowsとAlpine Linuxの結果は、同じ `PyEmuera.pyz` のSHA-256に結び付けています。正式回帰の試験器にもソースZIPのSHA-256を記録しています。本家Emuera1824+v24はWindowsの観測を参照します。

| 記録 | 内容 |
| --- | --- |
| [集計とビルド識別](summary.json) | 各OSの件数、正本のSHA-256、使用した製品と実行環境 |
| [主シナリオ](main.jsonl) | 2,898ケースのOS別比較、222ケースの追加観測 |
| [製品正式回帰](regression.jsonl) | OS別の試験結果とSKIPの理由 |
| [構文](syntax.jsonl) | 114ケースの診断、停止位置、出力の照合 |
| [補助](supplemental.jsonl) | 83モードの出力と期待値との比較 |

各ケースの `native_compatibility` は本家の保存済み観測との比較です。従来のPyEmuera 3.1.0との版間比較は `platforms` に保持しました。`platform_comparison` は同じ3.2.0ビルドを使ったWindowsとLinuxの照合です。出力の文字コードと行末、既知のログスナップショットの時刻付きファイル名を揃えた上で、残る差を記録しました。

222件の追加観測欄は元の観測を保持し、復元した入力、追加で確認した値、到達可能な停止位置を記録します。観測不足が残るケースは、その制限を明記しています。

JPEGはLinuxの参照GUIでも復号できます。一部のJPEGで本家との画素差があり、CMYK JPEGにも色差が残ります。WMFとEMF、および本家が受理する一部のTIFF・ICO形式はポータブル経路で未対応です。画素値の差はERBの `GGETCOLOR` から観測できます。

この報告で使った本家期待値は [native-expectations](native-expectations/) に固定しています。以後の再生に使う期待値は [cases/native-expectations](../../../cases/native-expectations/) を参照してください。
