# Optionally code-sign Windows executables with signtool.
#
# No-op (exits 0) when the signing secrets are not provided, so the build still
# produces an unsigned .exe. When WINDOWS_CERTIFICATE (base64 .pfx) and
# WINDOWS_CERTIFICATE_PWD are present, every .exe under the given directory is
# signed and timestamped.
#
# Usage: sign_windows.ps1 <directory-containing-exes>

param([Parameter(Mandatory = $true)][string]$Dir)

$ErrorActionPreference = "Stop"

if (-not $env:WINDOWS_CERTIFICATE -or $env:WINDOWS_CERTIFICATE -eq "") {
    Write-Host "==> Windows signing secrets not set — leaving executables unsigned."
    exit 0
}

$pfx = Join-Path $env:RUNNER_TEMP "ccu-cert.pfx"
[IO.File]::WriteAllBytes($pfx, [Convert]::FromBase64String($env:WINDOWS_CERTIFICATE))

# Locate signtool from the Windows SDK.
$signtool = Get-ChildItem "C:\Program Files (x86)\Windows Kits\10\bin\*\x64\signtool.exe" `
    -ErrorAction SilentlyContinue | Sort-Object FullName | Select-Object -Last 1
if (-not $signtool) { throw "signtool.exe not found (Windows SDK missing)." }

$exes = Get-ChildItem -Path $Dir -Recurse -Filter *.exe
foreach ($exe in $exes) {
    Write-Host "==> Signing $($exe.FullName)"
    & $signtool.FullName sign `
        /f $pfx /p $env:WINDOWS_CERTIFICATE_PWD `
        /fd SHA256 /tr http://timestamp.digicert.com /td SHA256 `
        $exe.FullName
    if ($LASTEXITCODE -ne 0) { throw "signtool failed for $($exe.FullName)" }
}

Remove-Item $pfx -Force
Write-Host "==> Windows signing complete."
