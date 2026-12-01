# MACROFUNC01 原Native読込ログ回収（2026-11-25）

この収録は、2026-11-11の命令網羅調査で隔離実行した本家Emueraの実行ディレクトリ `command-coverage-20261111/runs/isolated-native-ef18f413bab14fb689b70d3cbdd310de`（凍結調査アーカイブ SHA-256 b59b3978… の保持メンバー）から、MACROFUNC01（`declaration/#DEFINE`、関数型マクロの拒否）の読込時点ログと原本入力を回収したものです。公開ケースへ最小変更でつなぎ、元の判定 `different_scoped` と既存の観測記録は変更しません。

## 収録物

- `native.log` — 凍結実行ディレクトリの原本 `emuera.log` のバイト同一コピー（170バイト・UTF-16・SHA-256 1fda50e9…）。保存ログの3行は「Now Loading...」「警告Lv2:Header.ERH:1行目:関数型マクロは宣言できません」「ERHの読み込み中にエラーが発生したため処理を終了しました」で、この3行以外に警告の記録はありません。
- `fixture/ERB/Header.ERH`・`fixture/ERB/MACROFUNC01.ERB` — 凍結実行の原本入力（SHA-256 cb7f5efa…・8b7c76af…）。
- 設定 — 凍結実行の `emuera.config`（SHA-256 f08f478f…）は公開済み `harness/fixtures/emuera.config` と同一バイトのため、同じバイトの参照を再利用します。

## probe.json（原本非公開）

probe.json は capture_output に実行時のローカル個人ディレクトリパスを含むため、原本は公開候補に収録しません。代わりに `case-index.json` の `probe_record` に、公開できる事実だけを記録します。SHA-256 181d8937…、由来メンバー `command-coverage-20261111/runs/isolated-native-ef18f413bab14fb689b70d3cbdd310de/probe.json`、入力未送信、入力・exe・configの前後SHA一致、フルフレームBMP（1,401,494バイト）は未保持、保持クロップ（SHA-256 64b1bf0e…）は下記の関数型マクロ参照記録で公開参照済みです。

## 残る未観測

自然終了・終了コードのみが未観測です（捕捉後にハーネスが終了させたため）。読込時点の比較は回収した `native.log` で確定済みのため、追加観測にログ保全は必須ではなく、同一入力・configでの1走で自然終了と終了コードを記録すれば閉じられます。

## 参照

- 観測レコード: [../saved-case-observations/observations.json](../saved-case-observations/observations.json)（`/records/1064`）
- 関数型マクロ参照記録（クロップ・pyz stderr）: [../legacy226-restored/assets/U0624.json](../legacy226-restored/assets/U0624.json)

[English README](README.md)
