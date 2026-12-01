# 描画・スプライトのCLI観測を再照合する

[English](REPLAY_GRAPHICS.md)

WindowsとPython 3.12.10で、終了コードと標準出力・標準エラーの原バイトを再照合できます。実行器は調査ZIPのSHA-256を確認し、manifestと照合した入力・設定を新規ディレクトリに復元します。保存結果に対応するPyEmueraのビルドを用意してください。

| PyEmuera | SHA-256 | 対象 |
| --- | --- | --- |
| 公開版3.0.0 | `8a7b3697b97155c4dc994c8349c6756bb0401000d3bbccd8e85ff046e3774b35` | 描画の準備と背景操作の4件 |
| 開発版（描画比較時） | `5ab5fcca17232d57b74b7eb5ab227af9a0210aec483c084cf4119f7e9c53bc05` | 描画・スプライト・背景の84件 |
| 開発版（スプライトの停止・戻り値を是正後） | `0804d03f6d46489ec8d3f73ff7acf4e87e1ea4b179b851b39150add71fe90059` | スプライトの6件 |

[ブラウザ版リファレンス](../docs/survey-browser.html)の「ケース」で、再照合したいケースIDを確認します。調査ファイルの展開先ルートで次を実行してください。

~~~text
python -I -B tools/replay_graphics_cli.py SURVEY_ZIP PYEMUERA_PYZ NEW_OUTPUT --survey-sha256 SURVEY_ZIP_SHA256 --case GRAPHICS234_spritedispose-expression-direct
~~~

配布された調査ZIPのSHA-256を指定します。`--case`を省くと、指定したエンジンに対応する全観測を再照合します。複数の`--case`も指定できます。本家の実行環境とPCを共有する場合は、`--coordination LOCK_DIRECTORY`で既存の本家・性能測定用ロックの有無を確認できます。

`NEW_OUTPUT`には原出力とJSONの比較結果が保存されます。終了コード0は指定ケースの保存CLI観測との一致を表します。差がある場合は、出力を保存して終了コード1を返します。

本家のログ・画像は各ケースから参照できます。CLIの照合範囲は、値、診断、停止です。画像出力は[本家ハーネスの手順](../harness/README.ja.md)、[GSAVE・GLOADの実行器](../harness/replay_graphics232_exact.py)、[GUIの保存観測](../evidence/graphics-gui-observations-20261117/README.ja.md)を参照してください。