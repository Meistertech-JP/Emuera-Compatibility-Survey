# CLASSIC243の表示領域 / CLASSIC243 display areas

元のERBと設定で、本家Emuera1824+v24とPyEmuera 3.1.0開発候補 f034 をWindowsの隔離デスクトップで実行しました。キー入力は送っていません。GETKEY／GETKEYTRIGGEREDの非アクティブ時の値・副作用も、当時の本家ログと一致しました。

| 実行体 | ERBの幅×高さ | 独立したWin32計測 |
| --- | --- | --- |
| 本家Emuera | 760×461 | 描画用の子コントロール 760×461、フォーム全体のクライアント領域 778×504 |
| PyEmuera 3.1.0開発版 f034 | 640×450 | クラシックコンソールのクライアント領域 640×450 |

この表のPyEmuera 640×450は、`geometry-receipt.zip`内でpinされるf034の**3.1.0開発版**と、その実行時のWin32コンソール計測です。公開3.0.0の値ではありません。旧2ホスト記録では、本家ログが760/461、公開3.0.0の`public-01`ログが、最小化され継承されたコンソール上で0/0でした。実行環境が異なるため、この旧記録は同値性・不一致の判定ではなく、両ケースの判定は`unverified`のままです。

後続のホスト別計測では、本家EmueraのERB値760×461が、フォーム外枠778×504ではなく、フォーム内の描画用子コントロール760×461と一致しました。PyEmuera f034 3.1.0開発版では、ERB値640×450がそのCLIコンソールclient計測640×450と一致しました。Nativeソースの直接定義は[`EmueraConsole.cs`（CLIENTWIDTH/HEIGHT）](https://gitlab.com/EvilMask/emuera.em/-/blob/9608cf62feee531778dc2a7360937cfa8e3817bd/Emuera/UI/Game/EmueraConsole.cs#L254-255)で、`window.MainPicBox.Width/Height`を返します。同コミットの[`MainWindow.cs`（MainPicBoxの配置・寸法）](https://gitlab.com/EvilMask/emuera.em/-/blob/9608cf62feee531778dc2a7360937cfa8e3817bd/Emuera/UI/Framework/Forms/MainWindow.cs#L543-544)では、描画領域をメニュー下に配置し、設定幅と入力行を除いた高さを与えます。このソース参照は公式プロジェクトの当該コミットに対する契約確認で、ピン済みexeのソースとのバイト同一性を主張するものではありません。

寸法の原票とケース別リンクは[geometry index](CLASSIC243/geometry-index.json)および[geometry receipt ZIP](CLASSIC243/geometry-receipt.zip)を参照してください。`geometry.zip`のNative側resultには同一runのERB値・フォーム階層・子control寸法・ログが含まれますがPIDはありません。別ファイル`native-launcher.json`のPIDと外側client寸法をgeometry runのPIDへ結び付けてはいません。両ホストの数値観測から導く結論はホストごとの値の範囲に限り、相互の寸法一致や描画ピクセル一致は結論しません。

We ran the original ERB and configuration on Native Emuera1824+v24 and the pinned PyEmuera f034 **3.1.0 development build** on isolated Windows desktops without sending keystrokes. Inactive GETKEY and GETKEYTRIGGERED values and side effects matched the original Native log. Native reported 760×461, matching the measured drawing child, while its outer form client area measured 778×504. The separate f034 CLI run reported 640×450, matching its Win32 console client area. That 640×450 result is not from public PyEmuera 3.0.0. The historical two-host logs instead show Native 760/461 and public 3.0.0 0/0 in a minimized inherited console; because those host conditions differ, both historical case verdicts remain `unverified`.

In the official Emuera.EM source at commit `9608cf62feee531778dc2a7360937cfa8e3817bd`, [`EmueraConsole.cs`](https://gitlab.com/EvilMask/emuera.em/-/blob/9608cf62feee531778dc2a7360937cfa8e3817bd/Emuera/UI/Game/EmueraConsole.cs#L254-255) directly returns `window.MainPicBox.Width` and `.Height`; [`MainWindow.cs`](https://gitlab.com/EvilMask/emuera.em/-/blob/9608cf62feee531778dc2a7360937cfa8e3817bd/Emuera/UI/Framework/Forms/MainWindow.cs#L543-544) positions and sizes that drawing control. This confirms the source contract at that commit; it does not attest byte-identical source for the pinned executable. See the [geometry index](CLASSIC243/geometry-index.json) and [geometry receipt ZIP](CLASSIC243/geometry-receipt.zip) for the retained case-specific records. The Native `geometry.zip` result contains same-run ERB values, form hierarchy, child bounds, and log, but no PID. The separate `native-launcher.json` PID and outer-client measurement are not attributed to the geometry run. The finite conclusion is per-host numeric measurement; it does not claim cross-host dimension parity or pixel equality.

Windowsで調査ZIPを展開し、Python 3.12.10で次を実行します。第2引数は共有ロック用の既存フォルダーです。 / Extract the survey ZIP on Windows and run the following with Python 3.12.10. The second argument names the existing shared lock directory.

```text
python -I -B evidence/skip-call-classic-original-historical/replay_classic243.py F034.pyz LOCK_DIRECTORY NEW-RECEIPT.zip
```

[実測原票 / Raw capture](CLASSIC243/geometry-receipt.zip) · SHA-256 `f5e750d19501878721720f2c62900d8d99ae0c066808ed28a10babcf286c65a9`

保存原票は調査ZIPの展開先でオフライン検証できます。旧ログの値、追試ログの値、各ホストのWin32採取値を確認します。元の寸法2件の判定は `unverified` のままです。

The extracted survey package can verify the archived logs and later Win32 measurements offline. The two dimensions retain their historical `unverified` verdicts.

```text
python -I -B harness/verify_historical_observations.py --case CLASSIC243_CLIENTWIDTH_state --case CLASSIC243_CLIENTHEIGHT_state
```
