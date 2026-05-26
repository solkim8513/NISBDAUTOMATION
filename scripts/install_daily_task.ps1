param(
    [Parameter(Mandatory = $true)]
    [string]$WorkbookPath,
    [string]$TaskName = "BD Risk Alert Agent Daily Check",
    [string]$Time = "08:00",
    [string]$PythonCommand = ""
)

$ErrorActionPreference = "Stop"
$ScriptPath = Join-Path $PSScriptRoot "run_daily_agent.ps1"

$Action = New-ScheduledTaskAction `
    -Execute "powershell.exe" `
    -Argument "-NoProfile -ExecutionPolicy Bypass -File `"$ScriptPath`" -WorkbookPath `"$WorkbookPath`" -PythonCommand `"$PythonCommand`""

$Trigger = New-ScheduledTaskTrigger -Weekly -DaysOfWeek Monday,Tuesday,Wednesday,Thursday,Friday -At $Time
$Settings = New-ScheduledTaskSettingsSet -StartWhenAvailable -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries

Register-ScheduledTask `
    -TaskName $TaskName `
    -Action $Action `
    -Trigger $Trigger `
    -Settings $Settings `
    -Description "Runs the local Human-in-the-Loop BD Risk Alert Agent and prepares a Sol review draft. It does not send email." `
    -Force

Write-Host "Installed scheduled task: $TaskName"
Write-Host "Schedule: weekdays at $Time"
Write-Host "Workbook: $WorkbookPath"
Write-Host "Nothing will be sent automatically."
