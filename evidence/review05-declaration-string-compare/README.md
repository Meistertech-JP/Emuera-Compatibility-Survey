# Declarations and string comparisons

Six [case records](batch-summary.json) compare the values visible in the
archived Emuera 1.824+v24 screenshots with Windows and Alpine Linux replay.
The text files are transcriptions of selected visible lines. The underlying
images remain linked from each case record.

- DECL22 compares the event call sequence with both `#PRI` and `#LATER`.
  The screenshot also shows the duplicate modifier warning. The comparison
  covers the resulting event order and completion marker.
- DECL28 compares the two saved character fields and the temporary field
  after `LOADDATA`. The archived configuration belongs at
  `csv/_fixed.config`. The historical replay ZIP put this file at the
  root. The Native-based replay restores the recorded location, keeping
  the file's bytes. The separate Native GUI configuration is represented
  by its previously recorded SHA-256.
- The four STRCMP probes cover case, empty and Japanese strings, plus
  integer controls. The current replay reproduces the selected values
  and completion lines on both systems.

## 宣言と文字列比較

[6ケース](batch-summary.json)について、Emuera 1.824+v24の保存画像に写った値を
WindowsとAlpine Linuxの再生結果と照合しました。各記録から画像と転記テキストを確認できます。

- DECL22では `#PRI` と `#LATER` の両方を指定したときのイベントの呼び出し順と
  完了行を照合しました。重複指定の警告も画像に残っています。
- DECL28では `LOADDATA` 後のキャラ保存変数2項目と一時変数を照合しました。
  旧再生ZIPは固定設定をルートに置いていたため、本家記録の `csv/_fixed.config` に
  戻しました。設定ファイルの内容は同じです。別の本家GUI用設定は、保存票にある
  SHA-256で識別しています。
- STRCMPの4ケースでは、大文字・小文字、空文字、日本語文字列の比較と整数の
  対照条件について、結果の値と完了行を照合しました。
