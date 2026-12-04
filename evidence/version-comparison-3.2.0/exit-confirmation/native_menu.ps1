param([int]$GamePid,[string]$Trace)
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName UIAutomationClient,UIAutomationTypes
$all = [Windows.Automation.TreeScope]::Descendants
$children = [Windows.Automation.TreeScope]::Children
$any = [Windows.Automation.Condition]::TrueCondition
$pidFilter = [Windows.Automation.PropertyCondition]::new([Windows.Automation.AutomationElement]::ProcessIdProperty, $GamePid)
$desktop = [Windows.Automation.AutomationElement]::RootElement
function Log($rows) {
  $rows | Add-Content -LiteralPath $Trace -Encoding utf8
}
function ExpandOrInvoke($item) {
  $pattern = $null
  if ($item.TryGetCurrentPattern([Windows.Automation.ExpandCollapsePattern]::Pattern,[ref]$pattern)) {
    $pattern.Expand()
    return
  }
  if ($item.TryGetCurrentPattern([Windows.Automation.InvokePattern]::Pattern,[ref]$pattern)) {
    $pattern.Invoke()
    return
  }
  throw "No ExpandCollapse or Invoke pattern"
}
try {
  $deadline = [datetime]::UtcNow.AddSeconds(15)
  do {
    $windows = $desktop.FindAll($children, $pidFilter)
    $menu = $windows | ForEach-Object {
      $_.FindAll($all, $any) | Where-Object {
        $_.Current.ControlType.ProgrammaticName -eq 'ControlType.MenuItem' -and $_.Current.Name -like '*ファイル*'
      }
    } | Select-Object -First 1
    if (!$menu) { Start-Sleep -Milliseconds 150 }
  } while (!$menu -and [datetime]::UtcNow -lt $deadline)
  if (!$menu) {
    $windows | ForEach-Object {$_.FindAll($all, $any)} | ForEach-Object {
      Log ($_.Current.ControlType.ProgrammaticName + ' ' + $_.Current.Name)
    }
    throw "File menu missing"
  }
  Log ('Menu: ' + $menu.Current.Name)
  ExpandOrInvoke $menu
  $exit = $menu.FindAll($all, $any) | Where-Object {
    $_.Current.ControlType.ProgrammaticName -eq 'ControlType.MenuItem' -and $_.Current.Name -like '*終了*'
  } | Select-Object -First 1
  if (!$exit) {
    $exit = $desktop.FindAll($children, $pidFilter) | ForEach-Object {$_.FindAll($all, $any)} | Where-Object {
      $_.Current.ControlType.ProgrammaticName -eq 'ControlType.MenuItem' -and $_.Current.Name -like '*終了*'
    } | Select-Object -First 1
  }
  if (!$exit) { throw "Exit menu missing" }
  Log ('Command: ' + $exit.Current.Name)
  ExpandOrInvoke $exit
} catch {
  Log $_.ToString()
  exit 1
}
