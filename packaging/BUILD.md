# Developer and Build Documentation

This document covers running MiLaS from source, executing its test suite,
building native standalone packages, and validating release archives.
For end-user download and launch instructions, see the [README](../README.md).

## Running from source

Use Python 3.11 or newer with Tcl/Tk support and the `uv` project manager.
On Linux, Tkinter may need to be installed separately for the selected Python
interpreter. Use the appropriate packages for your distribution and Python
installation.
A graphical desktop environment is required to launch MiLaS.
The platform-specific requirements below apply to native release builds,
not to ordinary source execution.

Run the following commands from the project root (the directory containing
`pyproject.toml` and `uv.lock`).

1. Set up the project environment, including its development dependencies:

   ```bash
   uv sync --locked
   ```

2. Launch MiLaS:

   ```bash
   uv run --no-sync milas
   ```

   Alternatively, launch the application module directly:

   ```bash
   uv run --no-sync python -m milas.app
   ```

## Running tests

After setting up the project environment as described above, run the test
suite from the project root:

```bash
uv run --no-sync pytest
```

The tests cover the scientific model, selected GUI behavior, packaging
configuration, and release staging and validation. Passing the test suite
is not a substitute for testing the actual standalone packages on their
respective target operating systems.

## Standalone release builds

MiLaS is a Tkinter desktop application. Matplotlib embeds its plots using the
TkAgg canvas. Python's `tkinter` module is part of the standard library, while
Tcl/Tk must also be present in the Python build environment and included in
standalone output. The native build scripts use Nuitka's `tk-inter` support to
collect Tcl/Tk libraries and data. NumPy support is supplied by Nuitka's
standard package configuration; the former `numpy` plugin is deprecated and
does no work. Matplotlib data is likewise included by its Nuitka package
configuration, so an explicit all-data inclusion is redundant. Nuitka's
documented Tk plugin can discover Tcl/Tk library directories;
the staging check records the actual runtime files and fails if it cannot find
the Tcl/Tk runtime.

Build tools are pinned separately from application runtime dependencies in
`requirements-build-*.txt`. The application runtime is synchronized from
`uv.lock`.

### Linux x86_64

Build on an x86_64 Linux system that meets the following requirements:

- glibc 2.35 (the exact version required by the current build script).
- `dpkg-query` and the corresponding package ownership, version, and copyright
  metadata under `/usr/share/doc/` for native system library provenance.
- A working native compiler toolchain, `uv`, and the required system tools,
  including `curl`, `sha256sum`, `tar`, `readelf`, `ldd`, and `ldconfig`.
- A graphical environment and the Python/Tk setup described below.

Nuitka does not bundle glibc. The pinned build baseline helps preserve
compatibility with older glibc-based Linux systems. The script checks the
architecture and exact glibc version before building. The current native
provenance checks require compatible dpkg package metadata; native builds on
other package-management systems are not currently supported by this workflow.
These build requirements do not imply that end users must use the same Linux
distribution.

The Linux build uses the tested pyenv interpreter at
`$HOME/.pyenv/versions/3.12.16/bin/python`. Before running the build, verify that
this interpreter is installed and reports Python 3.12.16, Tk 8.6, and
`TkDefaultFont` as DejaVu Sans. The build script checks these requirements and
stops with an explanatory error if they are not met. It creates or reuses the
project-local `.venv-xft` environment with that interpreter; `uv` does not
install or select a different Python for this Linux build. The script also
clears any activated `VIRTUAL_ENV` and checks that `.venv-xft` has the requested
pyenv installation as its base interpreter. Runtime sync, packaging
dependencies, TkAgg validation, Nuitka, and license staging all run through
`.venv-xft/bin/python`.

From the project root (the directory containing `pyproject.toml`), run:

```bash
test -x "$HOME/.pyenv/versions/3.12.16/bin/python"
bash packaging/build-linux.sh
```

The script checks the interpreter, Linux architecture, and glibc; synchronizes
the locked application dependencies into `.venv-xft`; installs the Linux build
tools into that same environment; verifies Tkinter, the Tk 8.6 default font,
and Matplotlib's TkAgg canvas; enables Nuitka's `tk-inter` plugin and packages
MiLaS data. Nuitka's built-in package configuration supplies NumPy and
Matplotlib runtime components. It starts with clean compiler and release
directories; checks for NumPy's `_multiarray_umath` and `_umath_linalg` native
extensions and Matplotlib's rc/font data; and verifies Tcl/Tk payloads before
staging notices. After tar creation, a Python archive-member validator checks
the exact expected paths directly. This avoids a `tar | grep -q` false failure
under shell `pipefail`. The tar archive stores numeric owner/group IDs 0/0
without local user or group names. Build in a neutral user profile because
compiled runtimes may also contain build paths.

Run the build on a Linux system meeting the requirements above, then inspect
and test the resulting archive locally. The script writes
`deliverables/MiLaS-linux-x86_64.tar.gz`. It contains a
`MiLaS-linux-x86_64/` folder with `MiLaS.bin`, the bundled runtime, assets,
`README.md`, `LICENSE`, `NOTICE`, `THIRD_PARTY_NOTICES.md`, the
`LGPL-2.1-Section-6-Additional-Permission.md`, and generated
`LICENSES/Tcl-Tk-runtime-files.txt`, both upstream Tcl/Tk license texts,
`LICENSES/OpenSSL-Apache-2.0.txt`, `LICENSES/GNU-LGPL-2.1.txt`, the matching
GCC source RPM under `SOURCE/`, the locked Python distribution licenses, and
`BUNDLED_RUNTIME_INVENTORY.md`. The build downloads the pinned AlmaLinux
`gcc-8.5.0-28.el8_10.alma.1.src.rpm` from the URL recorded in
`THIRD_PARTY_NOTICES.md`, checks its SHA-256 before staging, and stops if the
source or license text does not match the expected provenance. The stager
matches bundled libquadmath and libgfortran independently by pinned ELF build
IDs. It writes `SOURCE/LIBQUADMATH-SOURCE.md` and
`SOURCE/LIBGFORTRAN-SOURCE.md` with binary hashes, source RPM checksum, source
locations, and license-text checksums. The libgfortran row uses GCC 8.5.0
GPL-3.0-or-later WITH GCC Runtime Library Exception 3.1, never NumPy aggregate
wheel metadata. The complete
corresponding source RPM is included inside the same release archive, so it is
available from the same downloaded archive as the Linux binary without
depending on a separate source download remaining online. The generated
manifest records the actual ELF consumer and `$ORIGIN` search path used to
load the separate library. The package carries the Section 6 additional
permission for modifications and reverse engineering required to debug
libquadmath changes, while the other PolyForm Noncommercial terms remain in
force. These source and linkage checks are not release approval. The stager also copies the OpenSSL license from
`packaging/licenses/`, records the actual build interpreter's OpenSSL version
and resolves the Linux `_ssl` shared-library source/package when available.
Nuitka's compilation report is retained under `build/deploy/` for
local provenance review but is not copied into the archive because it may
contain machine-specific paths. The inventory is generated from this build's
actual ELF payload: file hashes are matched to installed wheel `RECORD`
metadata and the selected CPython runtime; other shared libraries must match
the local dynamic-loader cache and a `dpkg`-owned file. The corresponding
Debian package copyright file is copied to `LICENSES/Linux-packages/`. The
inventory records only archive-relative payload paths and includes package,
version, declared license, notice path, and evidence. CPython extension modules
are attributed to CPython only when their source path is linked to CPython by
Nuitka's report or the selected interpreter's standard-library extension
directory; their `ldd` dependencies are listed separately, and bundled
dependencies must have their own inventory rows and notices. System libraries
are hash-matched against loader-cache candidates (including resolved SONAME
targets), then verified through `dpkg` ownership, package version, and the
package copyright file. This handles versioned payload names that differ from
the SONAME alias. No license is inferred from a filename. Absolute source paths
are stripped from all generated inventory fields. Anything without verified
component, version, license, and included notice provenance is marked
unresolved, and final archive validation fails until it is classified. It does
not reuse a Windows inventory.

If any Linux payload remains unresolved, the build writes a local-only report
to `build/deploy/native-provenance-diagnostics.json` before archive validation
fails. It contains each staged file's full local path, SHA-256 and ELF build ID,
`readelf` dynamic entries, `ldd` resolutions, matching Nuitka report source
records, `dpkg` package/version data, and available package copyright/license
records. Nuitka's `${sys.real_prefix}` source token is resolved to the selected
interpreter's `sys.base_prefix`; loader-reported paths are retained while
dpkg ownership is also retried against resolved and `/lib`/`/usr/lib`
usr-merged spellings. Failed ownership queries and their diagnostics are
recorded rather than misread as a package name. This diagnostic file is not copied into the release. You can also run
the same collection explicitly from the project root:

```bash
.venv-xft/bin/python packaging/diagnose_native_provenance.py \
  build/deploy/MiLaS.dist build/release/MiLaS-linux-x86_64 \
  --nuitka-report build/deploy/nuitka-report.xml \
  --output build/deploy/native-provenance-diagnostics.json
```

The JSON intentionally contains local absolute paths for troubleshooting; do
not publish or include it in the archive. Review each record's source/package
evidence before assigning a component or license. Missing evidence stays
unresolved, and the archive validator remains blocking.

End-user launch:

```bash
tar -xzf MiLaS-linux-x86_64.tar.gz
cd MiLaS-linux-x86_64
./MiLaS.bin
```

The host still needs a compatible Linux desktop stack, graphics drivers, and
system libraries used by Tcl/Tk and Matplotlib.

### Windows x86_64

Build on Windows 10/11 x64 or Windows Server 2022 x64 with the Visual Studio
C++ build tools (`dumpbin.exe`, `cl.exe`, and `nmake.exe`) available on `PATH`.
Use an x64 Visual Studio Developer PowerShell under a neutral build user.
Run from the project root without redirecting native stderr into a pipeline
(on Windows PowerShell 5.1 that can abort on ordinary tool status messages):

```powershell
Set-ExecutionPolicy -Scope Process Bypass
.\packaging\build-windows.ps1
```

The script synchronizes the locked CPython 3.12.16 environment, verifies the
Tkinter and TkAgg imports, enables Nuitka's `tk-inter` plugin, and creates a
standalone folder. Nuitka's built-in package configuration collects NumPy and
Matplotlib components without the deprecated NumPy plugin or redundant
Matplotlib package-data option.

Output: `deliverables/MiLaS-windows-x64.zip`. It contains a
`MiLaS-windows-x64/` folder with `MiLaS.exe`, the bundled runtime, Tcl/Tk data,
assets, and the project README/license/notice files. Windows staging also
generates `BUNDLED_RUNTIME_INVENTORY.md` and
`LICENSES/Tcl-Tk-runtime-files.txt`, and copies the Tcl/Tk license texts,
`LICENSES/OpenSSL-Apache-2.0.txt`, and locked Python distribution licenses.
License collection checks installed `importlib.metadata` file entries, the
wheel `RECORD`, and Core Metadata `License-File` declarations; it prints a
per-distribution count and fails with those details if no license text can be
located.
Install the latest supported [Microsoft Visual C++ Redistributable (x64)](https://aka.ms/vc14/vc_redist.x64.exe) directly from Microsoft on the build
host and target systems. It must be at least as recent as the runtime required
by the compiled application and native dependencies. Visual Studio C++ build
tools are still required on the build host, but no REDIST source directory is
needed. No Microsoft runtime DLLs or installers are included in the archive.

Before the CRT audit, `prepare_windows_zlib.py` downloads the pinned official
zlib 1.4 source ZIP from https://www.zlib.net/zlib14.zip and verifies its
SHA-256 (`38bc7ed1c8ac3c870a159623deacf74a46c393ae1ad23f1dca1ed8e272deb058`).
For offline or interrupted builds, set `MILAS_ZLIB_SOURCE_ARCHIVE` to the
absolute path of a previously downloaded official `zlib14.zip`, for example
`$env:MILAS_ZLIB_SOURCE_ARCHIVE = 'C:\build-inputs\zlib14.zip'` in PowerShell.
The local archive is subject to the same size, pinned SHA-256, and ZIP-member
checks as a download. An invalid or missing explicitly selected local file
fails the build; the local path is not recorded in release evidence. Unset the
variable to use the normal upstream download.
It builds the unchanged upstream `win32/Makefile.msc` with MSVC x64, confirms
that the original staged zlib and Tcl DLLs match the selected CPython runtime,
and verifies the new DLL's architecture, version, required Tcl exports and
system CRT imports. The upstream dynamic example and a Tcl compression
roundtrip in an isolated CPython copy must pass with the replacement actually
loaded. The original uv-managed Python installation is not changed. Only the
standalone zlib DLL is replaced. The source ZIP, path-free build evidence
(`SOURCE/ZLIB-BUILD.json`), and zlib license accompany the replacement; build
intermediates, test Python and PDBs stay outside the release. The license
stager and final validator check hashes of the source ZIP, zlib DLL, Tcl DLL,
and license. These hashes reconcile the build record and archive; they do not
constitute independent proof of a reproducible binary build.

`prepare_windows_crt.py` scans the native files with `dumpbin` and checks PE
`OriginalFilename` metadata to identify app-local CRTs, including renamed
copies. It uses build-only `delvewheel` to rewrite NumPy's hash-suffixed
`msvcp140` imports to `msvcp140.dll`, retaining RECORD provenance and the source
and patched SHA-256 hashes. It verifies the installed system CRT is not older
than the removed v14 DLLs and rejects remaining imports of removed aliases.
Only then does it remove app-local CRT payloads. Microsoft DLLs are never
modified. The build runs `--verify-numpy-runtime` synchronously with a
system-only PATH, stages license evidence, and rejects prohibited payloads
in the resulting archive. SHA-256 checks link every audited native payload to
the final archive, preventing unchecked or changed files from being staged. A separate clean Windows target test is required
before release; a successful build-host probe alone is not sufficient.

The libffi DLL identifies ABI 8 but does not encode
its upstream release version; the inventory states this limitation rather
than inferring a release from the uv version. Staging includes the libffi,
zlib, OpenBLAS and LAPACK license texts.
NumPy's `numpy.libs/libscipy_openblas64_*.dll` receives both its separate
OpenBLAS BSD-3-Clause license and the bundled LAPACK BSD-3-Clause-Attribution
notice. The `kiwisolver/_cext.pyd` inventory row points directly to its
staged `LICENSE` and identifies the license as BSD-3-Clause.
The inventory records actual Windows files and the OpenSSL/CPython version
reported by the uv-managed Python distribution. The build script checks the
generated files before packaging and verifies their entries in the resulting
ZIP with the same direct archive-member validator.

End-user launch:

1. Install or update the Microsoft Visual C++ Redistributable (x64) if needed.
2. Extract `MiLaS-windows-x64.zip`.
3. Open the extracted `MiLaS-windows-x64` folder and run `MiLaS.exe`.

## Bundled educational documentation

Both standalone archives include `README.md`, `CITATION.cff`, the learning
examples and scientific background under `docs/`, and their referenced images
under `assets/`. Staging preserves these relative paths and archive validation
checks their presence. The future UI design and social preview are not bundled.

## Runtime licensing and validation

`THIRD_PARTY_NOTICES.md` describes the Python, OpenSSL, Tcl/Tk, Matplotlib,
NumPy, NASA texture, and other third-party components. The stager records the
actual Tcl/Tk and OpenSSL versions reported by that platform's build
interpreter, lists platform-specific native files and their source/license,
writes `BUNDLED_RUNTIME_INVENTORY.md`, and writes
`LICENSES/Tcl-Tk-runtime-files.txt`. It copies separate Tcl and Tk license
texts, the Apache 2.0 license for OpenSSL 3.x, the complete LGPL 2.1 text for libquadmath, the GPL 3.0 and GCC Runtime
Library Exception 3.1 texts for libgfortran, and the matching GCC source RPM, the CPython PSF
license, and the locked Python distribution license files. Linux package copyright notices
are included only for dpkg packages whose file bytes match native payload in
that Linux build. The archive validator inspects actual tar/ZIP members,
rejects absolute machine paths and unresolved entries, and compares the
inventory against every archived ELF/PE payload; it fails on omissions, extra
rows, missing license references, or any unresolved native binary. Inspect
each generated inventory against its platform's final archive; Linux and
Windows contents and OpenSSL versions must not be assumed identical. The Linux
archive validator additionally checks that bundled libquadmath and libgfortran
match their pinned build IDs, license texts, source RPM, and separate inventory
rows. It checks that the bundled libquadmath has the
verified ELF build ID, that its per-build SHA-256 in `SOURCE/LIBQUADMATH-SOURCE.md`
matches the actual archived file, and that the exact pinned GCC source RPM and
the complete LGPL text are present with their verified hashes. It also checks
the actual ELF consumer's `DT_NEEDED` entry and `$ORIGIN` RPATH/RUNPATH, which
document the intended separately replaceable shared-library mechanism under
LGPL 2.1 section 6(b). The additional permission is included to address LGPL section 6 modification
and debugging rights while retaining the remaining PolyForm Noncommercial
terms. A Linux release is not validated until it is rebuilt locally and the
resulting archive passes the strict inventory and evidence checks.

The top-level `LICENSE` and `NOTICE` cover original MiLaS contributions.
Third-party license texts under `LICENSES/` apply only to their respective
components and do not modify the MiLaS license.

Do not treat the notices as a conclusion that any license obligations have
been met. Confirm applicable source, attribution, redistribution, and
third-party terms for each platform package before distributing it. The
standalone packages remain separate from the source ZIP.

## Manual release testing

After each native build, test its archive on a clean target machine or VM that
has neither Python nor uv installed. Extract it outside the source checkout;
launch it; verify both globe textures load; exercise the orbit, comparison
table, annual-insolation plot, all parameter sliders and quick comparisons;
confirm slider release redraws once; and test SPACE pause/resume and globe
rotation. Also confirm the Tcl/Tk runtime files and license are present in the
archive. Linux and Windows release builds are platform-specific and must be
built and tested on their respective operating systems.

## Validating existing release archives

The archive validator can also be run against existing release packages
without rebuilding them. Use the validator from the source revision matching
the release being checked. Run the following commands from the project root,
using a compatible Python environment and adjusting the archive paths if
necessary.

Linux archive:

```bash
python packaging/verify_release_archive.py \
  deliverables/MiLaS-linux-x86_64.tar.gz MiLaS-linux-x86_64
```

Windows archive (PowerShell):

```powershell
python packaging/verify_release_archive.py deliverables/MiLaS-windows-x64.zip MiLaS-windows-x64
```

The second argument is the expected top-level directory inside the archive.
This check examines the archived payload and its license and provenance
evidence; it does not compile or launch the application. Successful archive
validation does not replace platform-specific launch tests, security checks,
or confirmation of applicable redistribution rights.
