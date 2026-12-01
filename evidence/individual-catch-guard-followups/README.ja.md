# 命令形式ごとのENDCATCH追試

元の共有TRYCCALLの記録を維持し、同じERBの命令語だけをTRYCCALLFORM・TRYCJUMP・TRYCJUMPFORMに替えて別々に観測しました。各投入データ、環境ごとの出力、実際の実行日時とSHA-256は索引にあります。

本家2走ずつと現行PyEmueraは6行目の欠落ENDCATCH警告と3マーカーの順序が一致しました。公開3.0.0は4行目で `E_SYNTAX` を出し、マーカーには未到達です。本家はログ取得後に所有プロセスを終了したため自然終了は未観測です。

再実行時は、索引で選んだケースの `runs` に従い、ERBと設定の添付バイトをそれぞれ `ERB/CASE.ERB` と `emuera.config` に置き、空の `CSV` フォルダーを作ります。本家はWindows GUIで通常起動し、保存ログができるまでキーを入れません。PyEmueraでは `python PyEmuera.pyz --debug --no-wait .` をゲームフォルダーで実行します。
