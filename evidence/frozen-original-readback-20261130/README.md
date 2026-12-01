# 保存原票からの読み戻し / Readback from preserved records

[English](#english)

## 日本語

`debugger-and-readonly-save.json` は設定命令10件と、読み取り専用セーブの削除1件の比較記録です。原本は凍結7z内の相対パスとSHA-256で識別できます。設定命令は本家のデバッガー画面とPyEmuera 3.0.0のデバッガーから、停止時の3個の結果スロットをそれぞれ2回読み取っています。2回とも同じ実行の停止点です。掲載した出力は該当するコンソール欄とデバッガー応答です。機械固有の起動パスやウィンドウ情報を含むファイル全体は原本側にあります。

セーブ削除では本家2走の読み取り専用ファイルと、公開3.0.0側の初期ファイル設定・原stdout・原stderr・履歴を確認しました。両側は同じファイル内容を使い、本家は `save03.sav`、PyEmueraは `.pyemuera/saves/3.json` に配置していました。本家は5行目で削除を拒否しました。公開3.0.0では同じ5行目の `E_INTERNAL` を原バイトで再現し、3.1.0候補では `E_SAVE_IO` を観測しました。[本家の比較票](../save-io-boundaries-20261113-204/delete_readonly/manifest.json)・[CLI再実行](readonly-save-replay.json)

Windowsでこの失敗条件を確認する場合は、上記の比較票が指すERBと設定を使い、新しいバリアント用ディレクトリーの `.pyemuera/saves/3.json` に読み取り専用ファイルを用意してから `python PyEmuera-3.0.0.pyz --debug <variant>` を実行します。内容の同一性まで要求する場合は `readonly-save-replay.json` のSHAと一致する保全原本が必要です。

`pilot-crop-provenance.json` は4ケースの本家画面クロップ5枚について、元画像のSHA-256と切り出し矩形を記録しています。画像は実行中に撮影された表示領域です。

展開先のルートから `python -I -B tools/query.py --case-evidence <ケースID>` を実行すると、収録した比較票と画像を照合できます。

## English

`debugger-and-readonly-save.json` covers ten configuration-command cases and one attempt to delete a read-only save. Relative member paths and SHA-256 identify the original files in the frozen 7z archive. For the configuration commands, the Emuera debugger and the PyEmuera 3.0.0 debugger each read three result slots twice at the same stop within one execution. This package contains the relevant console fields and debugger responses. Complete captures with host-specific launch paths and window metadata remain in the original archive.

For the deletion case, the readback verified the read-only slots from two Native runs, the original public 3.0.0 file setup and its stdout, stderr and saved history. The same file content was staged as `save03.sav` in Native Emuera and `.pyemuera/saves/3.json` in PyEmuera. Native Emuera rejected deletion at line 5. The public 3.0.0 replay reproduced the original line-5 `E_INTERNAL` and output bytes. The 3.1.0 candidate returned `E_SAVE_IO` at the same line. [Native comparison](../save-io-boundaries-20261113-204/delete_readonly/manifest.json) · [CLI replay](readonly-save-replay.json)

On Windows, stage the ERB and configuration listed in the comparison, create a read-only file at `.pyemuera/saves/3.json` in a fresh variant directory and run `python PyEmuera-3.0.0.pyz --debug <variant>`. Reproduction with the same file content requires the preserved original identified by SHA-256 in `readonly-save-replay.json`.

`pilot-crop-provenance.json` records each source image's SHA-256 and crop rectangle for five Native display crops covering four cases. The crops show the display during execution.

From the package root, run `python -I -B tools/query.py --case-evidence <case-id>` to check the included comparison and image references.
