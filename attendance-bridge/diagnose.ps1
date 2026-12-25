# Read-only Windows discovery. Run after installing vendor software and plugging in P208.
$ErrorActionPreference = "Continue"
Write-Host "OS architecture: $([Environment]::OSVersion); 64-bit OS: $([Environment]::Is64BitOperatingSystem)"
Write-Host "PowerShell 64-bit process: $([Environment]::Is64BitProcess)"
Write-Host "Matching connected devices:"
Get-PnpDevice -PresentOnly -ErrorAction SilentlyContinue |
    Where-Object { $_.FriendlyName -match 'Solution|ZKTeco|ZKSoftware|Fingerprint|P208' } |
    Select-Object Status, Class, FriendlyName | Format-Table -AutoSize
Write-Host "Registered SDK class names:"
foreach ($view in @([Microsoft.Win32.RegistryView]::Registry32, [Microsoft.Win32.RegistryView]::Registry64)) {
    $root = [Microsoft.Win32.RegistryKey]::OpenBaseKey([Microsoft.Win32.RegistryHive]::ClassesRoot, $view)
    try {
        $root.GetSubKeyNames() | Where-Object { $_ -match 'zkem|zkteco|solution.*sdk' } | ForEach-Object {
            Write-Host "$view : $_"
        }
    } finally {
        $root.Dispose()
    }
}
Write-Host "Diagnostics complete. Device detection alone does not confirm reading attendance logs."
