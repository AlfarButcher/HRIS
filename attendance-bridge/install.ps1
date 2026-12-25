# Run as the Windows account that will operate the USB adapter.
param(
    [Parameter(Mandatory=$true)][string]$SerialNumber,
    [Parameter(Mandatory=$true)][string]$AdapterPath,
    [Parameter(Mandatory=$true)][string]$StartAt,
    [string]$Endpoint = "https://rdw.biz.id/api/fingerprint/events"
)
$ErrorActionPreference = "Stop"
if (!(Test-Path -LiteralPath $AdapterPath -PathType Leaf)) {
    throw "Vendor adapter executable not found. Complete the SDK hardware pilot first."
}
if ($SerialNumber -notmatch '^[A-Za-z0-9._-]+$') {
    throw "Use a verified serial number containing letters, digits, dots, hyphens or underscores."
}
[void][datetime]::ParseExact($StartAt, "yyyy-MM-dd HH:mm:ss", [Globalization.CultureInfo]::InvariantCulture)
$Python = (Get-Command python.exe -ErrorAction Stop).Source
& $Python -c "import sys,sqlite3; assert sys.version_info >= (3, 10)"
if ($LASTEXITCODE -ne 0) { throw "Python 3.10+ with SQLite is required." }
$InstallDir = Join-Path $env:LOCALAPPDATA "AlfarBridge\$SerialNumber"
New-Item -ItemType Directory -Path $InstallDir -Force | Out-Null
Copy-Item -LiteralPath (Join-Path $PSScriptRoot "bridge.py") -Destination $InstallDir -Force
$ConfigPath = Join-Path $InstallDir "config.json"
$config = @{
    endpoint = $Endpoint
    serial_number = $SerialNumber
    adapter_command = @((Resolve-Path -LiteralPath $AdapterPath).Path)
    start_at = $StartAt
    poll_seconds = 30
}
[IO.File]::WriteAllText($ConfigPath, ($config | ConvertTo-Json), [Text.UTF8Encoding]::new($false))
$BridgePath = Join-Path $InstallDir "bridge.py"
& $Python $BridgePath configure-token --config $ConfigPath
if ($LASTEXITCODE -ne 0) { throw "Token configuration failed." }
$TaskName = "Alfar Attendance Bridge $SerialNumber"
$User = [Security.Principal.WindowsIdentity]::GetCurrent().Name
$Action = New-ScheduledTaskAction -Execute $Python -Argument ('"{0}" run --config "{1}"' -f $BridgePath,$ConfigPath) -WorkingDirectory $InstallDir
$Trigger = New-ScheduledTaskTrigger -AtLogOn -User $User
$Settings = New-ScheduledTaskSettingsSet -MultipleInstances IgnoreNew -RestartCount 3 -RestartInterval (New-TimeSpan -Minutes 1) -ExecutionTimeLimit ([TimeSpan]::Zero) -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries
Register-ScheduledTask -TaskName $TaskName -Action $Action -Trigger $Trigger -Settings $Settings -User $User -RunLevel Limited -Force | Out-Null
Start-ScheduledTask -TaskName $TaskName
Write-Host "Bridge task registered for $User. Verify adapter and server transactions before cutover."
