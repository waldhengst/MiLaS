#!/usr/bin/env python3
"""Build pinned zlib from upstream source; replace only the standalone DLL."""
from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import urllib.request
import zipfile
from pathlib import Path, PurePosixPath

from prepare_windows_crt import sha256_file
from windows_zlib_policy import (
    VERSION, SOURCE_URL, SOURCE_SHA256, SOURCE_PATH, MANIFEST_PATH, LICENSE_PATH,
    BUILD_COMMAND, DLL_PATH, TCL_PATH, license_digest, validate_evidence, version_tuple,
)


def _imports(pe, name):
    result = set()
    for attr in ("DIRECTORY_ENTRY_IMPORT", "DIRECTORY_ENTRY_DELAY_IMPORT"):
        for entry in getattr(pe, attr, []):
            if entry.dll.lower() == name.lower().encode("ascii"):
                for item in entry.imports:
                    if not item.name:
                        raise RuntimeError(f"Unexpected ordinal import from {name}")
                    result.add(item.name.decode("ascii"))
    return result


def _exports(pe):
    return {entry.name.decode("ascii") for entry in pe.DIRECTORY_ENTRY_EXPORT.symbols if entry.name}


def _system_only_env() -> dict[str, str]:
    # Windows environment names are case-insensitive; a plain dict is not.
    env = {key.upper(): value for key, value in os.environ.items()}
    system_root = env.get("SYSTEMROOT")
    if not system_root:
        raise RuntimeError("Windows SYSTEMROOT is missing from the environment")
    env["PATH"] = str(Path(system_root) / "System32") + ";" + system_root
    for key in ("PYTHONHOME", "PYTHONPATH", "TCL_LIBRARY", "TK_LIBRARY"):
        env.pop(key, None)
    return env


def _probe(python: Path, code: str, *args: str) -> str:
    # Fresh process and system-only PATH: no accidental compiler DLL fallback.
    env = _system_only_env()
    return subprocess.check_output([str(python), "-I", "-c", code, *args], env=env,
                                   text=True, timeout=60).strip()


_VERSION_PROBE = """import ctypes, sys
lib = ctypes.CDLL(sys.argv[1])
lib.zlibVersion.restype = ctypes.c_char_p
print(lib.zlibVersion().decode('ascii'))
"""
_TCL_PROBE = """import ctypes, sys, tkinter as tk
from pathlib import Path
root = tk.Tk()
root.withdraw()
k = ctypes.WinDLL('kernel32', use_last_error=True)
k.GetModuleHandleW.argtypes = [ctypes.c_wchar_p]
k.GetModuleHandleW.restype = ctypes.c_void_p
k.GetModuleFileNameW.argtypes = [ctypes.c_void_p, ctypes.c_wchar_p, ctypes.c_uint]
k.GetModuleFileNameW.restype = ctypes.c_uint
h = k.GetModuleHandleW('zlib1.dll')
if not h:
    raise RuntimeError('Tcl did not load zlib1.dll')
buf = ctypes.create_unicode_buffer(32768)
if not k.GetModuleFileNameW(h, buf, len(buf)):
    raise ctypes.WinError(ctypes.get_last_error())
p = Path(buf.value).resolve()
if p != (Path(sys.base_prefix) / 'DLLs/zlib1.dll').resolve():
    raise RuntimeError('Tcl loaded a different zlib DLL')
lib = ctypes.CDLL(str(p))
lib.zlibVersion.restype = ctypes.c_char_p
if lib.zlibVersion().decode('ascii') != sys.argv[1]:
    raise RuntimeError('Tcl loaded the wrong zlib version')
data = b'MiLaS zlib test' * 1000
if root.tk.call('zlib', 'decompress', root.tk.call('zlib', 'compress', data)) != data:
    raise RuntimeError('Tcl zlib roundtrip failed')
root.destroy()
print('Tcl zlib roundtrip: OK')
"""


def _stage_source(source: Path) -> None:
    # An explicitly supplied local copy is useful for offline or interrupted builds.
    # It must pass exactly the same pinned upstream checksum as a download.
    limit = 16 * 1024 * 1024
    local = os.environ.get("MILAS_ZLIB_SOURCE_ARCHIVE")
    if local is not None:
        if not local.strip():
            raise RuntimeError("MILAS_ZLIB_SOURCE_ARCHIVE is empty")
        try:
            with Path(local).open("rb") as handle:
                data = handle.read(limit + 1)
        except OSError as exc:
            raise RuntimeError("Cannot read MILAS_ZLIB_SOURCE_ARCHIVE") from exc
    else:
        try:
            with urllib.request.urlopen(SOURCE_URL, timeout=60) as response:
                data = response.read(limit + 1)
        except OSError as exc:
            raise RuntimeError("Cannot download pinned zlib source; set MILAS_ZLIB_SOURCE_ARCHIVE to a verified local zlib14.zip") from exc
    if len(data) > limit:
        raise RuntimeError("Upstream zlib source exceeds size limit")
    source.write_bytes(data)
    if sha256_file(source) != SOURCE_SHA256:
        raise RuntimeError("Upstream zlib source checksum mismatch")


def prepare(dist: Path, work: Path) -> None:
    if sys.platform != "win32" or os.environ.get("VSCMD_ARG_TGT_ARCH", "").lower() != "x64":
        raise RuntimeError("zlib build requires an x64 Visual Studio developer shell")
    import pefile  # build-only dependency supplied by delvewheel
    from stage_release_licenses import _windows_file_product_version

    dist = dist.resolve(strict=True)
    work = work.resolve()
    # The caller supplies a new directory within the clean build/deploy tree.
    work.mkdir(parents=True, exist_ok=False)
    base = Path(sys.base_prefix)
    original = base / "DLLs" / DLL_PATH
    target = dist / DLL_PATH
    tcl = dist / TCL_PATH
    if not original.is_file() or sha256_file(original) != sha256_file(target):
        raise RuntimeError("Standalone zlib DLL does not match selected CPython source")
    if sha256_file(base / "DLLs" / TCL_PATH) != sha256_file(tcl):
        raise RuntimeError("Standalone Tcl DLL does not match selected CPython source")
    if [p.resolve() for p in dist.rglob(DLL_PATH)] != [target.resolve()]:
        raise RuntimeError("Expected exactly one standalone zlib1.dll")
    original_hash = sha256_file(original)
    original_version = _probe(Path(sys.executable), _VERSION_PROBE, str(original))
    if _windows_file_product_version(original) not in (original_version, original_version + ".0", original_version + ".0.0"):
        raise RuntimeError("Original zlib version metadata and loaded version disagree")

    source = work / "zlib14.zip"
    _stage_source(source)
    with zipfile.ZipFile(source) as handle:
        for member in handle.infolist():
            p = PurePosixPath(member.filename)
            if (not p.parts or p.parts[0] != "zlib-1.4" or ".." in p.parts
                    or p.is_absolute() or "\\" in member.filename or ":" in member.filename):
                raise RuntimeError("Unexpected zlib ZIP member")
        handle.extractall(work)
    source_dir = work / "zlib-1.4"
    subprocess.run(["nmake.exe", "/f", r"win32\Makefile.msc"], cwd=source_dir, check=True)
    replacement = source_dir / DLL_PATH
    if _windows_file_product_version(replacement) not in (VERSION, VERSION + ".0", VERSION + ".0.0"):
        raise RuntimeError("Built zlib PE version differs from pinned release")
    if _probe(Path(sys.executable), _VERSION_PROBE, str(replacement)) != VERSION:
        raise RuntimeError("Built zlib runtime version differs from pinned release")
    new_pe = pefile.PE(str(replacement))
    tcl_pe = pefile.PE(str(tcl))
    if new_pe.FILE_HEADER.Machine != 0x8664 or tcl_pe.FILE_HEADER.Machine != 0x8664:
        raise RuntimeError("Tcl/zlib architecture mismatch")
    required = _imports(tcl_pe, DLL_PATH)
    if not required or not required.issubset(_exports(new_pe)):
        raise RuntimeError("Built zlib does not supply all Tcl imports")
    # Reject other direct/delay importers; a changed dependency topology needs review.
    for binary in dist.rglob("*"):
        if binary.is_file() and binary.suffix.lower() in (".dll", ".pyd", ".exe") and binary != tcl:
            pe = pefile.PE(str(binary))
            try:
                if _imports(pe, DLL_PATH):
                    raise RuntimeError(f"Unexpected zlib consumer: {binary.relative_to(dist)}")
            finally:
                pe.close()
    toolset = os.environ.get("VCToolsVersion", "").strip()
    system_crt = Path(os.environ["SystemRoot"]) / "System32" / "vcruntime140.dll"
    crt_version = _windows_file_product_version(system_crt)
    if version_tuple(crt_version) < version_tuple(toolset):
        raise RuntimeError("Update the x64 Visual C++ Redistributable before building zlib")
    crt_pe = pefile.PE(str(system_crt))
    crt_imports = _imports(new_pe, "vcruntime140.dll")
    if not crt_imports or not crt_imports.issubset(_exports(crt_pe)):
        raise RuntimeError("System vcruntime140.dll lacks required zlib imports")
    for pe in (new_pe, tcl_pe, crt_pe):
        pe.close()
    # Test the dynamic example with no compiler/toolchain DLLs on PATH.
    env = _system_only_env()
    result = subprocess.check_output([str(source_dir / "example_d.exe")], cwd=source_dir,
                                     env=env, text=True, timeout=60)
    if f"zlib version {VERSION}" not in result or "inflate with dictionary: hello, hello!" not in result:
        raise RuntimeError("Upstream dynamic zlib example did not complete as expected")
    print(result)
    # Same isolation as the validated manual test: never modify uv's installation.
    test_python = work / "python-test"
    shutil.copytree(base, test_python)
    shutil.copy2(replacement, test_python / "DLLs" / DLL_PATH)
    print(_probe(test_python / "python.exe", _TCL_PROBE, VERSION))
    record = {
        "version": VERSION, "source_url": SOURCE_URL, "source_sha256": SOURCE_SHA256,
        "build_command": BUILD_COMMAND, "architecture": "x64",
        "dll_sha256": sha256_file(replacement), "tcl_sha256": sha256_file(tcl),
        "original_dll_sha256": original_hash, "original_dll_version": original_version,
        "required_exports": sorted(required), "msvc_toolset": toolset,
        "system_vcruntime140_version": crt_version, "dynamic_example_test": "passed",
        "tcl_roundtrip_test": "passed", "loaded_zlib_version": VERSION,
    }
    notice = Path(__file__).parent / "licenses" / Path(LICENSE_PATH).name
    validate_evidence(record, source_hash=sha256_file(source), dll_hash=sha256_file(replacement),
                      tcl_hash=sha256_file(tcl), notice_hash=license_digest(notice.read_bytes()))
    # Only these verified artifacts leave the private build workspace.
    (dist / SOURCE_PATH).parent.mkdir(exist_ok=True)
    shutil.copy2(source, dist / SOURCE_PATH)
    (dist / MANIFEST_PATH).write_text(json.dumps(record, indent=2, sort_keys=True) + "\n", encoding="utf-8", newline="\n")
    shutil.copy2(replacement, target)
    if sha256_file(target) != record["dll_sha256"]:
        raise RuntimeError("Standalone zlib replacement hash mismatch")
    print(f"Prepared standalone zlib {VERSION}; SHA-256 {record['dll_sha256']}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dist", type=Path)
    parser.add_argument("work", type=Path)
    args = parser.parse_args()
    prepare(args.dist, args.work)
