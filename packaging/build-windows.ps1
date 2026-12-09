$ErrorActionPreference = 'Stop'
Set-Location (Join-Path $PSScriptRoot '..')

if ($env:PROCESSOR_ARCHITECTURE -ne 'AMD64' -or $env:VSCMD_ARG_TGT_ARCH -ne 'x64') {
    throw 'Build in an x64 Visual Studio Developer PowerShell on x64 Windows.'
}

uv python install 3.12.16
if ($LASTEXITCODE -ne 0) { throw 'uv python install failed.' }
$env:UV_PROJECT_ENVIRONMENT = Join-Path (Get-Location).Path '.venv'
uv sync --locked --managed-python --python 3.12.16
if ($LASTEXITCODE -ne 0) { throw 'uv sync failed.' }
uv pip install --python .venv\Scripts\python.exe -r packaging\requirements-build-common.txt
if ($LASTEXITCODE -ne 0) { throw 'Build dependency installation failed.' }

$Build = Join-Path (Get-Location).Path 'build\deploy'
if (Test-Path $Build) { Remove-Item $Build -Recurse -Force }
New-Item -ItemType Directory -Path $Build -Force | Out-Null
& .venv\Scripts\python.exe -m nuitka packaging\MiLaS.py `
    --mode=standalone `
    --enable-plugin=tk-inter `
    --include-package-data=milas `
    --include-distribution-metadata=milas `
    --windows-icon-from-ico=packaging/MiLaS.ico `
    --report="$Build\nuitka-report.xml" `
    --output-dir="$Build" `
    --output-filename=MiLaS.exe `
    --windows-console-mode=disable
if ($LASTEXITCODE -ne 0) { throw 'Nuitka build failed.' }

Write-Output "Build output: $Build\MiLaS.dist"
Write-Output 'Not a release archive. Package and review separately before distribution.'
