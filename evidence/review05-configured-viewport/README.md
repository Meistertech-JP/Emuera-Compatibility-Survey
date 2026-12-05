# GUIの描画領域 / GUI drawing area

WindowsとAlpine Linuxの実Tkで、どちらもCPythonとPyPyで照合しました。CLASSIC243は最小化起動、CASE228は通常起動です。本家Emuera 1.824+v24の保存ログと、描画領域760×461および完了が一致しました。HOST247は元のERB・設定がCLASSIC243と原バイト一致し、保存本家の2走行も同じ寸法でした。

LinuxのCASE228では、ウィンドウ配置の途中に760×400の通知があり、その後760×461へ更新されました。記録した元のERBが返した寸法は760×461です。

Windowsの古典コンソールは自身のクライアント領域640×450を返し、リダイレクトしたCASE228は5行目でE_PLATFORMとなりました。これは描画領域を持つGUIの比較とは別のホスト条件です。元の試行・判定を保全しています。

Both CPython and PyPy were checked in actual Tk windows on Windows and Alpine Linux. CLASSIC243 started minimized, and CASE228 started normally. The 760×461 drawing area and completion matched the retained Emuera 1.824+v24 logs. HOST247 uses byte-identical inputs to CLASSIC243 and has the same measurements in two saved Native runs.

Linux CASE228 briefly reported 760×400 during window layout before updating to 760×461. The original ERB reported 760×461 in the captured runs.

Windows classic conhost reported its own 640×450 client rectangle. Redirected CASE228 stopped with E_PLATFORM on line 5. These are separate host conditions. The original trials and verdicts are retained.
