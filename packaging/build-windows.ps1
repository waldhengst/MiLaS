$ErrorActionPreference = 'Stop'
$Root = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
Set-Location $Root

$UvVersion = (& uv --version).Trim()
Write-Output "Python package manager: $UvVersion"

if ($env:PROCESSOR_ARCHITECTURE -ne 'AMD64') {
    throw 'Build must run on x86_64 Windows.'
}
foreach ($Tool in @('dumpbin.exe', 'cl.exe', 'nmake.exe')) {
    if (-not (Get-Command $Tool -ErrorAction SilentlyContinue)) {
        throw "Build requires the Visual Studio C++ build tools: $Tool is missing from PATH."
    }
}
if ($env:VSCMD_ARG_TGT_ARCH -ne 'x64') {
    throw 'Build requires an x64 Visual Studio developer shell.'
}

$Build = Join-Path $Root 'build\deploy'
$Dist = Join-Path $Build 'MiLaS.dist'
$Release = Join-Path $Root 'build\release\MiLaS-windows-x64'
$Archive = Join-Path $Root 'deliverables\MiLaS-windows-x64.zip'
# Clear compiler and release outputs so previous Tcl/Tk or Python payloads cannot
# survive a new Nuitka build.
foreach ($Path in @($Build, $Release)) {
    if (Test-Path $Path) { Remove-Item $Path -Recurse -Force }
}
New-Item -ItemType Directory -Path $Build -Force | Out-Null
New-Item -ItemType Directory -Path (Join-Path $Root 'build\release') -Force | Out-Null

uv python install 3.12.16
if ($LASTEXITCODE -ne 0) { throw "uv python install failed." }
uv sync --locked --managed-python --python 3.12.16
if ($LASTEXITCODE -ne 0) { throw "uv sync failed." }
& .venv\Scripts\python.exe -c "import sys; sys.exit(0 if sys.version_info[:3] == (3, 12, 16) else 1)"
if ($LASTEXITCODE -ne 0) { throw "Windows build requires CPython 3.12.16." }
uv pip install --python .venv\Scripts\python.exe -r packaging\requirements-build-windows.txt
if ($LASTEXITCODE -ne 0) { throw "Build dependency installation failed." }
uv run --no-sync python -c "import tkinter; from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg; print('Tcl', tkinter.Tcl().eval('info patchlevel'), 'Tk', tkinter.TkVersion, 'TkAgg', FigureCanvasTkAgg.__name__)"
if ($LASTEXITCODE -ne 0) { throw "Tkinter/TkAgg validation failed." }
uv run --no-sync python -m nuitka packaging\MiLaS.py `
    --mode=standalone `
    --enable-plugin=tk-inter `
    --include-package-data=milas `
    --include-distribution-metadata=milas `
    --windows-icon-from-ico=packaging/MiLaS.ico `
    --output-dir="$Build" `
    --output-filename=MiLaS.exe `
    --windows-console-mode=disable `
    --quiet
if ($LASTEXITCODE -ne 0) { throw "Nuitka build failed." }

if (-not (Test-Path (Join-Path $Dist 'MiLaS.exe'))) {
    throw "Expected standalone executable missing: $Dist\MiLaS.exe"
}
foreach ($RelativePath in @(
    'matplotlib\mpl-data\matplotlibrc',
    'matplotlib\mpl-data\fonts\ttf\DejaVuSans.ttf'
)) {
    $PayloadPath = Join-Path $Dist $RelativePath
    if (-not (Test-Path $PayloadPath -PathType Leaf) -or (Get-Item $PayloadPath).Length -eq 0) {
        throw "Nuitka did not stage required Matplotlib data: $PayloadPath"
    }
}
foreach ($Pattern in @(
    (Join-Path $Dist 'numpy\_core\_multiarray_umath.*'),
    (Join-Path $Dist 'numpy\linalg\_umath_linalg.*')
)) {
    if (-not (Get-ChildItem -Path $Pattern -File -ErrorAction SilentlyContinue)) {
        throw "Nuitka did not stage a required NumPy native extension without the obsolete plugin: $Pattern"
    }
}
# Replace the Tcl zlib DLL before the CRT audit captures payload hashes.
uv run --no-sync python packaging\prepare_windows_zlib.py $Dist (Join-Path $Build 'zlib-build')
if ($LASTEXITCODE -ne 0) { throw 'Verified zlib build or compatibility test failed.' }
$CrtManifest = Join-Path $Build 'windows-crt-manifest.json'
uv run --no-sync python packaging\prepare_windows_crt.py $Dist `
    --manifest $CrtManifest `
    --dumpbin (Get-Command dumpbin.exe).Source `
    --delvewheel (Join-Path $Root '.venv\Scripts\delvewheel.exe')
if ($LASTEXITCODE -ne 0) {
    throw 'NumPy CRT import rewrite or external-runtime verification failed.'
}
$NumpyCheck = Join-Path $Dist 'MiLaS.exe'
# Do not let Visual Studio or the build interpreter supply missing CRT DLLs via PATH.
$SavedPath = $env:PATH
try {
    $env:PATH = "$env:SystemRoot\System32;$env:SystemRoot"
    $Probe = Start-Process -FilePath $NumpyCheck -ArgumentList '--verify-numpy-runtime' `
        -WorkingDirectory $Dist -Wait -PassThru
    if ($Probe.ExitCode -ne 0) {
        throw 'NumPy runtime verification with the centrally installed CRT failed.'
    }
} finally {
    $env:PATH = $SavedPath
}
Write-Output 'NumPy runtime verified without build-tool PATH entries.'
if (Test-Path $Release) { Remove-Item $Release -Recurse -Force }
New-Item -ItemType Directory -Path $Release -Force | Out-Null
Copy-Item (Join-Path $Dist '*') $Release -Recurse -Force
Copy-Item LICENSE, NOTICE $Release
uv run --no-sync python packaging\stage_release_licenses.py $Dist $Release `
    --python-source 'uv-managed CPython 3.12.16 (Astral python-build-standalone distribution)' `
    --windows-crt-manifest $CrtManifest
if ($LASTEXITCODE -ne 0) { throw "License staging failed." }
$RequiredReleaseFiles = @(
    'BUNDLED_RUNTIME_INVENTORY.md',
    'LICENSES\Tcl-Tk-runtime-files.txt',
    'LICENSES\Tcl-license.terms',
    'LICENSES\Tk-license.terms',
    'LICENSES\OpenSSL-Apache-2.0.txt',
    'LICENSES\zlib-1.4-LICENSE.txt',
    'SOURCE\zlib14.zip',
    'SOURCE\ZLIB-BUILD.json'
)
foreach ($RelativePath in $RequiredReleaseFiles) {
    $RequiredPath = Join-Path $Release $RelativePath
    if (-not (Test-Path $RequiredPath -PathType Leaf) -or (Get-Item $RequiredPath).Length -eq 0) {
        throw "Required release notice or inventory was not staged: $RequiredPath"
    }
}
New-Item -ItemType Directory -Path (Split-Path $Archive) -Force | Out-Null
if (Test-Path $Archive) { Remove-Item $Archive -Force }
Compress-Archive -Path $Release -DestinationPath $Archive
uv run --no-sync python packaging\verify_release_archive.py $Archive MiLaS-windows-x64
if ($LASTEXITCODE -ne 0) { throw "Release archive validation failed." }
Write-Output "Created $Archive"
