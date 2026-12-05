# GDRAWGの等倍判定と切り出しの境界

Emuera 1.824+v24で、幅4,095の切り出しを幅4,096へ描画したときの末尾と、3,000×3,000画像の端から切り出した不透明な矩形を1行の描画面に転送したときの画素を確認しました。前者では本家の等倍判定に従って描画先の末尾が残り、後者では縦クリップの影響で等倍コピーを使えない条件を確認しました。

本家から取得した14画素と戻り値2件は、修正後のWindows GDI+経路・ポータブル経路、Alpine Linuxのポータブル経路で一致しました。各OSでCPythonとPyPyを使用しました。直前のポータブル実装では14画素のうち11画素が異なりました。[本家の原票](native-outputlog.bin)・[採取条件](native.json)・[ERB](game/ERB/SCALE.ERB)

## GDRAWG translation bounds and clipped crops

The first fixture checks the last destination pixels when a 4,095-pixel crop is drawn at a requested width of 4,096. The second reads an opaque crop near the far edge of a 3,000-by-3,000 bitmap after it is clipped to one destination row.

The recorded 14 Native pixels and two return values match Windows GDI+, Windows portable, and Alpine Linux portable under CPython and PyPy. The previous portable build differed in 11 of the 14 sampled pixels. The fixture and log record the specific coordinates, results, and engine digests.

Copy the [fixture](game/) into an empty writable directory and create a `CSV` subdirectory. Run `python -B replay_checked.py /path/to/PyEmuera.pyz /path/to/game result.json --portable`. On Windows, omit `--portable` to use GDI+.
