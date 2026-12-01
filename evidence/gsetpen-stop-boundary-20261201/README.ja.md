# GSETPENの停止条件

[English](README.md)

固定したEmuera1824+v24の原票では、作成済み画像に対する2引数のGSETPENは、式・命令形式とも21行目で配列範囲外例外になりました。同梱の本家ソースでは2引数を宣言し、色を読んだあとに第3引数へアクセスしてからペンを設定します。3引数の対照はどちらも9行目で個数エラーです。ペン設定後の状態や描画結果は観測できていません。

同じERB・設定を使った3.1.0.dev1固定候補のCLI追試では、2引数が21行目で `E_UNSUPPORTED`、3引数が9行目で `E_ARGUMENT` でした。[過去の比較索引](../graphics-operator-and-regex-replays-current/index.json)には公開3.0.0の保存結果もあります。元ケースの判定は維持しています。

[実行原票とSHA-256](readback.json)に入力、保存本家ログの所在、ソースの行範囲、候補の実行条件を記載しています。CLIを再実行する場合は、指定のfixtureを作業フォルダーの `ERB/GRAPHICS233.ERB` と `emuera.config` に置き、空の `CSV` フォルダーを作ってください。
