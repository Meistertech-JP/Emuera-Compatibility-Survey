# UTF-16 の分割観測 / UTF-16 slice observations

各ケースの ERB/SLICE_RADIX.ERB と emuera.config を作業フォルダーへ配置し、空の CSV フォルダーを作成します。本家 Emuera1824+v24 はその作業フォルダーから起動し、保存された emuera.log の BEFORE・ARG1〜3・AFTER を照合します。公開 PyEmuera 3.0.0 は python PyEmuera.pyz <作業フォルダー> で起動し、同じマーカーを標準出力から確認します。本家ログの AFTER は隣接する2行を連結し、OUTPUTLOGの通知は比較から除きます。

For each case, restore ERB/SLICE_RADIX.ERB and emuera.config in a fresh variant directory with an empty CSV directory. Run Native Emuera1824+v24 from that directory and compare BEFORE, ARG1–3 and AFTER in emuera.log. Run public PyEmuera 3.0.0 with the variant directory as the argument and compare the same markers in stdout. Join only the two adjacent fragments of the Native AFTER line and omit OUTPUTLOG notices. The saved output contains numeric regex observations of the high or low surrogate. Natural Native exit was not observed.
