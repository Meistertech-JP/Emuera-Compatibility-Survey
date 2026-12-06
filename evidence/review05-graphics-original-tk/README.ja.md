# 本家の保存入力を使った画像27件の実Tk照合

[English](README.md)

画像・スプライトの27件を、保存済み本家と同じERB・設定、元のERBファイル名で再生しました。Windowsの実TkとAlpine LinuxのXvfb上の実Tkで、ゲームが記録した戻り値、変数、評価順、採取画素、停止を照合しました。ウィンドウは検証用に画面外へ配置しました。

- 25件は先行候補 `19383182` で両OSとも観測範囲内で一致しました。
- GSETPENの式形式・命令形式では、両OSで停止位置と停止前出力は一致し、診断理由の表示が異なっていました。修正版 `c4f3a94a` で2件を両OSで再生し、予期しない停止の見出しと理由の2行も一致しました。修正前後を別の観測として収録しています。
- GQUERY230の比較では、OBS230の3番・4番について、実測上2行に分かれた箇所だけを隣接順に連結しました。元の表示行は圧縮原票から参照できます。値や空白は変更していません。
- 端末で比較まで成立したのはGCLEARの2件とGQUERY230の1件です。実Tkの27件はGUIの観測として追記し、端末の未確認分は維持しています。

## 原票と再生

ケース、エンジン、比較した行・診断、原票メンバーのSHA-256は[観測索引](summary.json)と`cases/`にあります。原本の来歴と入力は[本家・既存実装の比較記録](../graphics-same-input-contract/index.json)、実Tkの保存履歴とJSONLは[原ログZIP](readbacks.zip)にあります。本家の終了コードは収録の観測範囲に含みません。

`probe_graphics_original_tk.py` で再生するには、fixture ZIPに `index.json` と索引が指すERB・設定を入れます。`index.json` は実行する `engine_sha256` と、ケースIDから元ファイル名別の `member`・`sha256` へ進む `cases` オブジェクトを持ちます。各元ファイル名、入力のSHA-256、および保存パスは本家・既存実装の比較記録の `files` にあります。

```console
python -B probe_graphics_original_tk.py /path/to/product-source /path/to/PyEmuera.pyz fixture.zip result
```
