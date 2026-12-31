# Reads and clicks a window through Windows UI Automation, like a screen reader.
#   drive.ps1 PID names | click NAME | click-last NAME | pick FILE
param([int]$Id, [string]$Action, [string]$Value = "")
$ErrorActionPreference = "Stop"
[Console]::OutputEncoding = [Text.Encoding]::UTF8
Add-Type -AssemblyName UIAutomationClient, UIAutomationTypes
$A = [System.Windows.Automation.AutomationElement]
$Scope = [System.Windows.Automation.TreeScope]

function Get-Condition($Property, $Wanted) {
    New-Object System.Windows.Automation.PropertyCondition($Property, $Wanted)
}
$window = $A::RootElement.FindFirst($Scope::Children, (Get-Condition $A::ProcessIdProperty $Id))
if ($null -eq $window) { throw "No window" }

if ($Action -eq "names") {
    $all = $window.FindAll($Scope::Descendants, [System.Windows.Automation.Condition]::TrueCondition)
    foreach ($item in $all) { if (-not $item.Current.IsOffscreen) { $item.Current.Name } }
} elseif ($Action -like "click*") {
    $named = $window.FindAll($Scope::Descendants, (Get-Condition $A::NameProperty $Value))
    $buttons = @($named | Where-Object {
        $_.Current.ControlType.ProgrammaticName -eq "ControlType.Button" -and
        -not $_.Current.IsOffscreen -and $_.Current.IsEnabled })
    $button = if ($Action -eq "click-last") { $buttons[-1] } else { $buttons[0] }
    if ($null -eq $button) { throw "No button $Value" }
    $button.GetCurrentPattern([System.Windows.Automation.InvokePattern]::Pattern).Invoke()
} elseif ($Action -eq "pick") {
    $dialog = $window.FindFirst($Scope::Descendants, (Get-Condition $A::ClassNameProperty "#32770"))
    if ($null -eq $dialog) { throw "No dialog" }
    $box = $dialog.FindFirst($Scope::Descendants, (New-Object System.Windows.Automation.AndCondition(
        (Get-Condition $A::AutomationIdProperty "1148"), (Get-Condition $A::ClassNameProperty "Edit"))))
    if ($null -eq $box) { throw "The dialog is not ready" }
    Add-Type -Namespace Native -Name User32 -MemberDefinition @"
[DllImport("user32.dll", CharSet = CharSet.Unicode)]
public static extern IntPtr SendMessageW(IntPtr window, uint message, IntPtr first, string second);
[DllImport("user32.dll")]
public static extern bool PostMessageW(IntPtr window, uint message, IntPtr first, IntPtr second);
"@
    $WM_SETTEXT = 0x000C; $WM_COMMAND = 0x0111; $IDOK = 1
    [void][Native.User32]::SendMessageW([IntPtr]$box.Current.NativeWindowHandle, $WM_SETTEXT, [IntPtr]::Zero, $Value)
    [void][Native.User32]::PostMessageW([IntPtr]$dialog.Current.NativeWindowHandle, $WM_COMMAND, [IntPtr]$IDOK, [IntPtr]::Zero)
}
