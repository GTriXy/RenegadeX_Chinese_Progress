param(
    [Parameter(Position = 0)]
    [string]$GameRoot,
    [switch]$Restore
)

$ErrorActionPreference = "Stop"
if (Get-Process -Name UDK -ErrorAction SilentlyContinue) {
    throw "Close Renegade X before installing or restoring the localization."
}
if ([string]::IsNullOrWhiteSpace($GameRoot)) {
    $GameRoot = Read-Host "Enter the Renegade X game folder"
}
$Installer = Join-Path $PSScriptRoot "install.py"
$Arguments = @($GameRoot)
if ($Restore) { $Arguments += "--restore" }
if (Get-Command py.exe -ErrorAction SilentlyContinue) {
    & py.exe -3 $Installer @Arguments
} elseif (Get-Command python.exe -ErrorAction SilentlyContinue) {
    & python.exe $Installer @Arguments
} else {
    throw "Install Python 3.11 or later, or use the standalone Windows installer from GitHub Releases."
}
exit $LASTEXITCODE
