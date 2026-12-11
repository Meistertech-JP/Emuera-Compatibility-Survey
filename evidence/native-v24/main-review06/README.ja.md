# 主シナリオの追加照合

[English](README.md)

Emuera 1.824+v24を基準に、review-05の主シナリオで未確認だった684件を追跡します。元の2,898ケース、条件キー、比較結果は保全しています。[元の再生記録](../playlist-replays-review05/README.ja.md)

`cases.jsonl` にはID、元の未確認理由、両OSの再比較、条件別の実測値、別経路の観測を記録しています。条件の一部に差があるときは、同じケースの他の観測が不足していても、該当条件と差を記録します。診断メッセージの差は、停止位置や原因が一致していても原文を追跡できます。[ケース別記録](cases.jsonl)・[集計と照合のSHA-256](summary.json)

端末の再比較には、両OSで保存した実行ストリームを利用しています。本家観測は実測した入力と条件に結び付けています。実GUI、実時計、テキスト保存形式、観測コードを補った入力で得た値は、条件の違いを明記します。Linuxの字体差は、搭載フォントと表示幅の実測から説明できる箇所だけに適用しています。

Surveyのルートからケースを照会できます。命令リファレンスでは、主シナリオの結果欄から「本家を基準にした両OSの再生結果」を開きます。

```sh
python -B -X utf8 tools/replay_survey.py main --mode evidence --case UIQUERY237_mousex_expr_normal
```

[収録した実測の原票](alternate-captures.zip)・[再比較の実行記録](recomparison.zip)・[独立して生成できる命令リファレンス](../../../docs/survey-browser.html)
