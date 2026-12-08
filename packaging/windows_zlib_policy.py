"""Path-free evidence contract for the separately built Windows zlib DLL."""
from __future__ import annotations

import hashlib
import re

VERSION = "1.4"
SOURCE_URL = "https://www.zlib.net/zlib14.zip"
SOURCE_SHA256 = "38bc7ed1c8ac3c870a159623deacf74a46c393ae1ad23f1dca1ed8e272deb058"
SOURCE_PATH = "SOURCE/zlib14.zip"
MANIFEST_PATH = "SOURCE/ZLIB-BUILD.json"
LICENSE_PATH = "LICENSES/zlib-1.4-LICENSE.txt"
LICENSE_SHA256 = "6c1535fe7c0b361446e6d2ec2d079d44ffd64ac274aa5f72fbf2e5b9153e57e3"
COMPONENT = "zlib (built from verified upstream source)"
BUILD_COMMAND = r"nmake.exe /f win32\Makefile.msc"
DLL_PATH = "zlib1.dll"
TCL_PATH = "tcl86t.dll"


def license_digest(data: bytes) -> str:
    # Git on Windows can check out the identical text with CRLF line endings.
    return hashlib.sha256(data.replace(b"\r\n", b"\n")).hexdigest()


def version_tuple(value: str) -> tuple[int, ...]:
    if not isinstance(value, str) or not re.fullmatch(r"\d+(?:\.\d+){2,3}", value):
        raise RuntimeError("Invalid MSVC/CRT version in zlib build evidence")
    parts = tuple(map(int, value.split(".")))
    return parts + (0,) * (4 - len(parts))


def validate_evidence(record: dict, *, source_hash: str, dll_hash: str,
                      tcl_hash: str, notice_hash: str) -> None:
    """Check build evidence against actual payload hashes and fixed policy."""
    fixed = {
        "version": VERSION, "source_url": SOURCE_URL,
        "source_sha256": SOURCE_SHA256, "build_command": BUILD_COMMAND,
        "architecture": "x64", "dll_sha256": dll_hash, "tcl_sha256": tcl_hash,
        "dynamic_example_test": "passed", "tcl_roundtrip_test": "passed",
        "loaded_zlib_version": VERSION,
    }
    extra = {"original_dll_sha256", "original_dll_version", "required_exports",
             "msvc_toolset", "system_vcruntime140_version"}
    if not isinstance(record, dict) or set(record) != set(fixed) | extra:
        raise RuntimeError("Unexpected zlib build evidence structure")
    if source_hash != SOURCE_SHA256 or notice_hash != LICENSE_SHA256:
        raise RuntimeError("zlib source archive or license checksum mismatch")
    if any(record[key] != value for key, value in fixed.items()):
        raise RuntimeError("zlib build evidence does not match the pinned policy or payload hashes")
    original = record["original_dll_sha256"]
    if not isinstance(original, str) or not re.fullmatch(r"[0-9a-f]{64}", original) or original == dll_hash:
        raise RuntimeError("Invalid original zlib DLL hash")
    if not isinstance(record["original_dll_version"], str) or not re.fullmatch(r"\d+\.\d+(?:\.\d+){0,2}", record["original_dll_version"]):
        raise RuntimeError("Invalid original zlib DLL version")
    exports = record["required_exports"]
    if (not isinstance(exports, list) or not exports
            or any(not isinstance(name, str) or not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", name) for name in exports)
            or exports != sorted(set(exports))
            or not {"inflate", "deflate", "zlibVersion"}.issubset(exports)):
        raise RuntimeError("Invalid Tcl zlib import/export evidence")
    if version_tuple(record["system_vcruntime140_version"]) < version_tuple(record["msvc_toolset"]):
        raise RuntimeError("System vcruntime140.dll is older than the zlib build toolset")


def evidence_text(record: dict) -> str:
    return (
        f"Built from pinned upstream zlib {VERSION} source ZIP SHA-256 {SOURCE_SHA256}; "
        f"MSVC x64 official Makefile; original CPython DLL SHA-256 {record['original_dll_sha256']}; "
        f"replacement payload SHA-256 {record['dll_sha256']}; "
        "Tcl import/export and isolated runtime tests passed; see SOURCE/ZLIB-BUILD.json"
    )
