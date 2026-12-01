# 本家のキー65解放時の観測 / Native observations with key 65 released

[固定入力と前回の比較票 / Fixed inputs and earlier comparison](index.json) · [キー状態の採取値 / Key-state samples](native-key65-sampling.json)

Emuera1824+v24を元のERB・設定で隔離入力デスクトップに起動しました。キー送信はありません。OSが本家の所有プロセスを前面と報告したときだけ、キー65の押下ビットを採取しました。GETKEYは299点、GETKEYTRIGGEREDは303点の全サンプルで非押下。最大採取間隔は16msで、最後の採取とDONE検出は同じ反復です。両ログは既に収録された本家原ログと原バイトで一致しました。

前面になる前、サンプルの間、本家の自然終了は観測していません。元のケース判定は当時の記録として保持しています。

Native Emuera1824+v24 ran the original ERB and configuration on an isolated input desktop. No keys were sent. The OS key-down bit for virtual key 65 was sampled only while the owned Native process was foreground. All 299 GETKEY samples and all 303 GETKEYTRIGGERED samples were released. The longest interval between samples was 16ms. The last sample and the DONE detection were recorded in the same iteration. Both logs match the earlier archived Native logs byte for byte.

The observation does not cover the interval before the Native process came to the foreground, time between samples, or natural process exit. The historical case verdicts are preserved.

保存観測の検証 / Verify the saved observations

```text
python -I -B evidence/active-key-foreground/verify_native_key65.py SURVEY_ZIP
```
