# Third-Party Notices

This file identifies third-party assets and software used by MiLaS. It does
not change or replace any third-party terms, and it does not establish that a
particular distribution meets all applicable license obligations. The
PolyForm Noncommercial License applies only to original MiLaS material that
waldhengst is entitled to license; it does not cover Python, Tcl/Tk,
Matplotlib, NumPy, the Earth texture, or other third-party components.

## Earth texture

Earth texture: Blue Marble: Next Generation, produced by Reto Stöckli, NASA
Earth Observatory, NASA Goddard Space Flight Center. Grayscale conversion for
MiLaS by waldhengst. Credit: NASA Earth Observatory. Source:
https://science.nasa.gov/earth/earth-observatory/blue-marble-next-generation/base-map/

NASA is not affiliated with, and does not endorse or recommend, MiLaS. See
NASA's media usage guidance:
https://www.nasa.gov/nasa-brand-center/images-and-media/

## Python runtime and locked distributions

MiLaS's runtime dependency set is resolved by `uv.lock`. The application
imports Matplotlib and NumPy directly. The listed transitive packages are part
of the runtime dependency closure. Standalone distributions must include the
applicable license and notice files from their actual installed packages under
`LICENSES/Python/`. See the [build and packaging guide](https://github.com/waldhengst/MiLaS/blob/main/packaging/BUILD.md)
for the release procedure.

| Role | Distribution | Locked version | License / terms | Source |
| --- | --- | --- | --- | --- |
| Runtime direct | Matplotlib | 3.11.2 | Matplotlib License Agreement; bundled fonts and other notices also apply | https://matplotlib.org/stable/project/license.html |
| Runtime direct | NumPy | 2.5.4 (2.4.6 for Python 3.11) | Wheel metadata: `BSD-3-Clause AND 0BSD AND MIT AND Zlib AND CC0-1.0` | https://numpy.org/doc/stable/license.html |
| Runtime transitive | contourpy | 1.4.0 (1.3.3 for Python <3.12) | BSD 3-Clause | https://pypi.org/project/contourpy/ |
| Runtime transitive | cycler | 0.12.1 | BSD 3-Clause | https://github.com/matplotlib/cycler/blob/main/LICENSE |
| Runtime transitive | fonttools | 4.69.1 | MIT; upstream external notices also apply where included | https://github.com/fonttools/fonttools/blob/main/LICENSE |
| Runtime transitive | kiwisolver | 1.5.1 | BSD-3-Clause (Modified BSD / New or Revised BSD) | https://github.com/nucleic/kiwi/blob/main/LICENSE |
| Runtime transitive | packaging | 26.3 | `Apache-2.0 OR BSD-2-Clause` | https://github.com/pypa/packaging/blob/main/LICENSE |
| Runtime transitive | Pillow | 13.0.0 | MIT-CMU plus notices for bundled codecs | https://github.com/python-pillow/Pillow/blob/main/LICENSE |
| Runtime transitive | pyparsing | 3.3.3 | MIT | https://github.com/pyparsing/pyparsing/blob/master/LICENSE |
| Runtime transitive | python-dateutil | 3.0.0 | Dual license as stated in its bundled `LICENSE` | https://github.com/dateutil/dateutil/blob/master/LICENSE |
| Runtime transitive | six | 1.17.0 | MIT | https://github.com/benjaminp/six/blob/main/LICENSE |
| Runtime transitive | tzdata | 2026.5 | Apache-2.0 | https://github.com/python/tzdata/blob/master/LICENSE |
| Development only | pytest | 9.2.0 | MIT | https://github.com/pytest-dev/pytest/blob/main/LICENSE |

The conditional package versions above follow the Python markers in
`uv.lock`. Python versions below 3.11 are not supported by MiLaS. The build
scripts currently pin CPython 3.12.16, for which the lock resolves NumPy 2.5.4
and contourpy 1.4.0. `pytest` and its development-only dependencies are not
part of the application runtime closure.

Standalone packages also contain a CPython runtime. Include the applicable
Python Software Foundation License Version 2 text and bundled third-party
notices from the actual CPython distribution. Python's `tkinter` module is Python standard
library code and is covered by the applicable CPython license; that is
separate from the license for the Tcl/Tk implementation it wraps.

## Native runtime components

The exact native payload depends on the platform, Python distribution and
Nuitka build. The following entries describe applicable upstream terms and
components identified in v1.0.0, not a declaration that all of them are
present in every future archive. Consult the license materials and
release-specific runtime information included with the actual distribution.
The [v1.0.0 notices](https://github.com/waldhengst/MiLaS/blob/v1.0.0/THIRD_PARTY_NOTICES.md)
record the detailed source mappings and runtime modifications for that release.

## OpenSSL, libffi and zlib

OpenSSL 3.x is licensed under Apache License 2.0; the reference text is in
`packaging/licenses/OpenSSL-Apache-2.0.txt`. Libffi uses the MIT license;
its reference text is in `packaging/licenses/libffi-LICENSE.txt`. Zlib is
subject to the zlib license. The separate Tcl zlib library and CPython's
own zlib implementation may have different versions. Include the original
copyright and license notices applicable to each actual bundled version.

- OpenSSL: https://www.openssl.org/source/license.html
- libffi: https://github.com/libffi/libffi
- zlib: https://www.zlib.net/

## Bundled fonts and image codecs

Matplotlib's bundled fonts include DejaVu (Bitstream Vera Font License) and
STIX (SIL Open Font License 1.1). Include their license files. Pillow's
license files also contain notices for bundled codecs and may differ by
platform. Use the actual installed distribution's complete notices.

## Tcl/Tk and Tkinter

Python's `tkinter` interface is part of the Python standard library. Tcl and
Tk are separate runtime components with their own `license.terms` files.
Include the applicable notices separately; reference texts are kept at
`packaging/licenses/Tcl-license.terms` and `packaging/licenses/Tk-license.terms`.
Their versions depend on the interpreter used for the build.

- Tcl: https://github.com/tcltk/tcl/blob/main/license.terms
- Tk: https://github.com/tcltk/tk/blob/main/license.terms

## OpenBLAS and LAPACK

NumPy wheels can include separate OpenBLAS libraries and LAPACK code. Retain
the upstream notices in addition to the NumPy distribution's own license
files. Reference texts are in `packaging/licenses/OpenBLAS-BSD-3-Clause.txt`
and `packaging/licenses/OpenBLAS-LAPACK-BSD-3-Clause-Attribution.txt`.

<!-- platform:windows:start -->
## Windows runtime libraries

The Windows v1.0.0 package used NumPy's OpenBLAS DLL, libffi and a replacement
zlib 1.4 DLL, and excluded Microsoft Visual C++ runtime DLLs after adjusting
imports of the hash-suffixed `msvcp140.dll` copy. It requires the separately
installed [Microsoft Visual C++ Redistributable (x64)](https://aka.ms/vc14/vc_redist.x64.exe).
Those modifications are not part of the simplified compilation workflow.

For subsequent releases, check the actual DLLs and applicable redistribution
rights, including the Microsoft Visual Studio license and REDIST list, and
state any external runtime requirements in the distributed README. The
presence of a DLL in a dependency wheel does not establish redistribution
rights. Microsoft's distribution guidance:
https://learn.microsoft.com/en-us/cpp/windows/redistributing-visual-cpp-files
<!-- platform:windows:end -->

<!-- platform:linux:start -->
## Linux runtime libraries and GCC source

Linux standalone packages may contain CPython extension modules, libraries
from Python wheels and shared libraries copied from the build host. Identify
the actual host packages and retain their copyright and license materials,
including any required source. System components not bundled with MiLaS
remain host requirements.

The v1.0.0 Linux NumPy wheel included separate GCC libgfortran and libquadmath
libraries, outside NumPy's aggregate wheel license metadata:

- libgfortran: GNU GPL 3 or later with GCC Runtime Library Exception 3.1.
- libquadmath: GNU LGPL 2.1 or later.

The corresponding source for those particular binaries is the AlmaLinux
`gcc-8.5.0-28.el8_10.alma.1.src.rpm`, SHA-256
`c94dbbd2cd6d5d01a5a6822ea18f8ce34942c25a80e17b4682d547d5e652dbd0`:
https://vault.almalinux.org/8/BaseOS/Source/Packages/gcc-8.5.0-28.el8_10.alma.1.src.rpm

It contains the GCC source tarball, build specification and patches. If the
same libraries are distributed, include this source RPM in `SOURCE/` and the
full applicable texts in `LICENSES/`: `GPL-3.0.txt`,
`GCC-Runtime-Library-Exception-3.1.txt` and `GNU-LGPL-2.1.txt`.
For changed binaries, establish the corresponding source anew.

Distribution with libquadmath requires compliance with the LGPL, including
section 6 conditions for the combined program. The v1.0.0 approach used a
separate, replaceable shared library (section 6(b)), a prominent LGPL notice
in README, the license and corresponding source, and the separate
[LGPL section 6 additional permission](LGPL-2.1-Section-6-Additional-Permission.md)
for the MiLaS material. Retain these conditions and verify replaceability for
any subsequent package using this distribution method. Include applicable
runtime copyright notices if the program displays them. See the v1.0.0
notices for the detailed original assessment and source identification.
<!-- platform:linux:end -->

## Build tools

Nuitka and its helper packages are pinned in `packaging/requirements-build-*.txt`.
Build tools are not automatically runtime dependencies. Any code or resources
from them actually included in a distribution remain subject to their own terms.
