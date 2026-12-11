# Building and releasing MiLaS

Run commands from the repository root. End-user instructions are in the
[README](../README.md).

## Run and test from source

Install [uv](https://docs.astral.sh/uv/) and Python 3.11 or newer with Tcl/Tk
support. A graphical desktop is required for GUI tests and normal use.

```bash
uv sync --locked
uv run --no-sync pytest
uv run --no-sync milas
```

On Windows, run pytest with `--capture=sys` (see the Windows test command
below).

## Build standalone applications

Use a neutral build account (including neutral paths and Git identity) and a
clean, committed source checkout. Record `git rev-parse HEAD` and the actual
Python, compiler and build-tool versions locally. Build each platform natively.
The scripts install the locked application dependencies, run Nuitka and leave
its standalone output and compilation report in `build/deploy/`. The report
may contain local paths; do not publish it. Keep the output and environment
until the release is complete. Rerunning the build replaces `build/deploy/`.

### Linux x86_64

Use x86_64 Linux with glibc 2.35 (Ubuntu 22.04 or Linux Mint 21.3), uv, a C/C++
toolchain, and [pyenv](https://github.com/pyenv/pyenv). Install the Python build
prerequisites, including Tcl/Tk 8.6 development libraries, before compiling
CPython. Use a graphical session with DejaVu Sans available. The tested
interpreter is installed under the neutral account:

```bash
PYTHON_CONFIGURE_OPTS=--enable-shared pyenv install 3.12.16
```

This setup is needed only if the interpreter is not already installed. Check
that `~/.pyenv/versions/3.12.16/bin/python -m tkinter` opens a Tk window.
Then build:

```bash
bash packaging/build-linux.sh
```

Output: `build/deploy/MiLaS.dist/MiLaS.bin` and `build/deploy/nuitka-report.xml`.

### Windows x64

Use Windows 10/11 x64, uv, and Visual Studio with the C++ x64 build tools
installed. The script installs uv-managed CPython 3.12.16. Start a fresh
64-bit PowerShell, not an already initialized x86 Developer PowerShell.
A separate x64 Developer PowerShell shortcut is not required. For the tested
Visual Studio 2026 Community installation, initialize the environment as follows
(adjust the installation path for other versions or editions):

```powershell
Set-ExecutionPolicy -Scope Process Bypass
& 'C:\Program Files\Microsoft Visual Studio\18\Community\Common7\Tools\Launch-VsDevShell.ps1' -Arch amd64 -HostArch amd64 -SkipAutomaticLocation
```

Check that `[Environment]::Is64BitProcess` is `True`,
`$env:PROCESSOR_ARCHITECTURE` is `AMD64`, and both
`$env:VSCMD_ARG_HOST_ARCH` and `$env:VSCMD_ARG_TGT_ARCH` are `x64`.
Ensure `uv` is on PATH (if installed under `$HOME\.local\bin`, add that
directory to PATH). Return to the repository root and run the script directly
(in PowerShell 5.1, do not pipe native stderr into Tee-Object).

```powershell
.\packaging\build-windows.ps1
```

Output: `build/deploy/MiLaS.dist/MiLaS.exe` and `build/deploy/nuitka-report.xml`.

Run the application tests using the interpreter from the actual build environment:

```bash
# Linux (use a graphical session or xvfb-run -a)
.venv-xft/bin/python -m pytest -q
```

```powershell
# Windows
.\.venv\Scripts\python.exe -m pytest -q -rs --capture=sys
```

Use `--capture=sys` on Windows to avoid intermittent Tcl/Tk initialization
errors observed with pytest's default file-descriptor capture. The `-rs` option
reports the reasons for any skipped tests. See [pytest issue #10364](https://github.com/pytest-dev/pytest/issues/10364).

## Package the application

Work on a copy of `MiLaS.dist`. Use a fresh staging directory; never overwrite
an existing candidate without first preserving it or explicitly discarding it.
Copy the project documentation and reference license materials using ordinary
filesystem tools (or a file manager). For example:

Linux:

```bash
release=build/release/MiLaS-linux-x86_64
mkdir -p build/release deliverables
mkdir "$release" && cp -a build/deploy/MiLaS.dist/. "$release/"
```

Continue only if the copy succeeded.

```bash
cp LICENSE NOTICE README.md THIRD_PARTY_NOTICES.md CITATION.cff "$release/"
cp LGPL-2.1-Section-6-Additional-Permission.md "$release/"
cp -r docs "$release/"
mkdir -p "$release/assets/branding" "$release/LICENSES" "$release/SOURCE"
cp assets/branding/logo.png "$release/assets/branding/"
cp -r assets/screenshots "$release/assets/"
cp packaging/licenses/* "$release/LICENSES/"
```

Windows (use a new staging directory):

```powershell
$ErrorActionPreference = 'Stop'
$Release = 'build\release\MiLaS-windows-x64'
if (Test-Path $Release) { throw 'Choose a fresh staging directory.' }
New-Item -ItemType Directory -Path $Release, 'deliverables' -Force | Out-Null
Copy-Item 'build\deploy\MiLaS.dist\*' $Release -Recurse
Copy-Item LICENSE, NOTICE, README.md, THIRD_PARTY_NOTICES.md, CITATION.cff $Release
Copy-Item LGPL-2.1-Section-6-Additional-Permission.md $Release
Copy-Item docs $Release -Recurse
New-Item -ItemType Directory -Path "$Release\assets\branding", "$Release\LICENSES", "$Release\SOURCE" -Force | Out-Null
Copy-Item assets\branding\logo.png "$Release\assets\branding"
Copy-Item assets\screenshots "$Release\assets" -Recurse
Copy-Item packaging\licenses\* "$Release\LICENSES"
```

### Third-party materials

Use [THIRD_PARTY_NOTICES.md](../THIRD_PARTY_NOTICES.md), the actual Nuitka report,
installed package metadata and the previous release's runtime inventory to
identify shipped components. `uv tree --locked --no-dev` lists the application
dependencies (use `UV_PROJECT_ENVIRONMENT=.venv-xft` on Linux). Copy the complete
license and copyright notices of shipped Python distributions from their
installed files (`*.dist-info/METADATA`, `License-File`, `RECORD`, `licenses/`,
and additional bundled notices). Preserve their relative paths under
`LICENSES/Python/<package>-<version>/`, including Matplotlib font, NumPy/OpenBLAS
and Pillow codec notices. Reuse reviewed materials from the same platform's
previous release only after confirming the components and notices still match.
The repository's reference texts alone are not a complete license bundle.

For native components, use the report and upstream notices, `readelf` and
`dpkg-query` on Linux, and DLL version information and `dumpbin /DEPENDENTS`
on Windows. Include applicable license texts, copyright notices and required
corresponding source. In particular:

- CPython, Tcl and Tk separately, OpenSSL, libffi and zlib: use actual shipped
  versions. A Tcl zlib DLL may differ from CPython's own zlib version.
- Linux host libraries: identify source packages and consult their copyright
  files under `/usr/share/doc/`; include any additional required texts/source.
- GCC libraries: for the same libgfortran and libquadmath binaries as v1.0.0,
  use the verified AlmaLinux source RPM and licenses documented in
  [THIRD_PARTY_NOTICES.md](../THIRD_PARTY_NOTICES.md). Confirm the wheel and ELF
  build IDs against the v1.0.0 runtime inventory, not just filenames. Download
  the RPM from its documented URL into `SOURCE/` and verify its SHA-256 before
  inclusion. For libquadmath, retain the LGPL notice, additional permission,
  corresponding source and verify the shared library is replaceable under LGPL
  section 6(b). Changed libraries require a new source/license review.
- Windows CRT: verify redistribution rights for the exact shipped DLLs under
  the applicable Visual Studio terms and REDIST list, including any renamed
  NumPy copies. Check their versions against the compiler's runtime requirements.
  A valid signature alone does not establish redistribution rights or compatibility.
  Do not remove imported DLLs without a working alternative.
  The v1.0.0 external VC++ Redistributable method is a fallback, not an automatic
  build step. Check the actual Tcl zlib DLL version and its security exposure
  before approving the unmodified runtime. If intervention is necessary, use
  the [v1.0.0 procedure](https://github.com/waldhengst/MiLaS/blob/v1.0.0/packaging/BUILD.md)
  as a reference and test the modified staging copy. Do not distribute until
  the CRT rights and zlib review have been resolved.

Record the actual components, versions, license/source references and included
materials in a short `THIRD_PARTY_RUNTIME.md` in the package. For unchanged
components, refer to the verified inventory of the previous release and record
any differences. Update the copied README and notices to match the actual
runtime and prerequisites, including LGPL notices where applicable. Remove
inapplicable platform-specific notices or clearly label historical references;
ensure that local document links resolve. Keep local evidence and full reports
outside the package. An archive with unresolved release blockers is a local
test candidate only.

### Create the release candidate

Linux:

```bash
tar --format=gnu --owner=0 --group=0 --numeric-owner -czf deliverables/MiLaS-linux-x86_64.tar.gz -C build/release MiLaS-linux-x86_64
```

Windows:

```powershell
tar.exe -a -cf deliverables\MiLaS-windows-x64.zip -C build\release MiLaS-windows-x64
if ($LASTEXITCODE -ne 0) { throw 'Archive creation failed.' }
```

A packaging correction only requires updating the staging copy, recreating the
archive and reviewing that new candidate. Recompile only if the build inputs
or application binary need to change.

## Release checklist

Review the final archives independently of compilation. Use standard tools and
manual inspection; no custom validator is required. Keep a brief local record
of results, including the source commit and hashes of the reviewed archives.

- [ ] **Source and tests:** Both builds match the intended source/version and
  locked dependencies; application tests pass. No unrelated local changes.
- [ ] **Archives:** `tar -tzf` / `unzip -t` and `unzip -l` (or `tar.exe -tf`)
  succeed as applicable. Inspect paths, ownership (Linux), required files,
  documentation and license materials. Extract each into a clean directory.
- [ ] **Function:** Launch the extracted application on a compatible target
  system without relying on the build environment or installed Python. Check
  fonts/icons, change orbital parameters, compare simulations and diagrams,
  rotate globes and close the application. Check the documented prerequisites.
- [ ] **Licenses:** Confirm the actual shipped components and all required
  license texts, notices, source and redistribution rights as described above.
  Resolve unknown or missing evidence before release; a manually verified
  source mapping is sufficient. Do not publish unresolved CRT distribution rights.
- [ ] **Privacy:** Review filenames, archive metadata, documentation and binary
  strings for known personal names, usernames, email addresses and local paths.
  On Linux use `tar -tvzf` and `grep -a -rilF -f /path/to/private-patterns.txt extracted-directory`
  (nonempty patterns, kept outside Git; exit 1 means no matches, 2 means error).
  Inspect metadata of included images with ExifTool if available. The same
  scan can be performed on the extracted Windows archive in Linux. Investigate
  matches and inspect compressed/embedded content as appropriate; a string scan
  alone does not prove anonymity. Do not publish private patterns or logs.
- [ ] **Security:** Review known vulnerabilities in the actual runtime and
  dependencies, using an established scanner (e.g. OSV-Scanner or pip-audit for
  Python packages) and upstream advisories for native libraries. Assess actual
  exposure, including Tcl zlib separately; record decisions. A scanner result
  alone neither establishes safety nor requires a custom library replacement.
- [ ] **Release:** Resolve actual functional, license, privacy and material
  security blockers. Generate SHA-256 hashes of the exact approved archives
  (`sha256sum` on Linux or `Get-FileHash -Algorithm SHA256` on Windows), publish
  `SHA256SUMS`, both archives and release notes under the matching Git tag.
  Do not rebuild or modify approved archives after hashing.

The [v1.0.0 build documentation](https://github.com/waldhengst/MiLaS/blob/v1.0.0/packaging/BUILD.md)
remains available for historical troubleshooting; its custom tools are not
required by this workflow.
