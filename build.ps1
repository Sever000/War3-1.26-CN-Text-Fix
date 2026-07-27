[CmdletBinding()]
param(
    [string]$Python = "py",
    [string[]]$PythonArgs = @("-3.11")
)

$ErrorActionPreference = "Stop"
$Repo = Split-Path -Parent $MyInvocation.MyCommand.Path
Push-Location -LiteralPath $Repo
try {
    & $Python @PythonArgs -m PyInstaller --noconfirm --clean .\War3CNTextFix.spec
    if ($LASTEXITCODE -ne 0) {
        throw "PyInstaller failed with exit code $LASTEXITCODE"
    }
    $Exe = Join-Path $Repo "dist\War3-1.26-CN-Text-Fix-v1.0.2.exe"
    if (-not (Test-Path -LiteralPath $Exe)) {
        throw "Expected executable was not created: $Exe"
    }
    Get-FileHash -Algorithm SHA256 -LiteralPath $Exe |
        ForEach-Object { "$($_.Hash)  War3-1.26-CN-Text-Fix-v1.0.2.exe" } |
        Set-Content -LiteralPath (Join-Path $Repo "dist\War3-1.26-CN-Text-Fix-v1.0.2.sha256") -Encoding ascii
    Get-Item -LiteralPath $Exe
    Get-Content -LiteralPath (Join-Path $Repo "dist\War3-1.26-CN-Text-Fix-v1.0.2.sha256")
}
finally {
    Pop-Location
}
