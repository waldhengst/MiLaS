"""Names reserved for Windows/MSVC runtime payloads, not for redistribution by MiLaS."""

import re
from pathlib import PurePosixPath

# Include canonical names, runtime variants, and wheel hash-suffixed copies.
_CRT_DLL = re.compile(
    r"(?:msvcp(?:[0-9]+|_win)|msvcr(?:[0-9]+|t)|vcruntime[0-9]+|concrt[0-9]+|"
    r"vcomp[0-9]+|vccorlib[0-9]+|vcamp[0-9]+|atl[0-9]+|mfc(?:m)?[0-9]+|ucrtbase|api-ms-win-crt-)"
    r"[a-z0-9_.-]*\.dll", re.I,
)
_HASH_SUFFIX = re.compile(r"-[0-9a-f]{32}\.dll$", re.I)
_V14 = re.compile(r"(?:msvcp|msvcr|vcruntime|concrt|vcomp|vccorlib|vcamp|atl|mfc|mfcm)140[a-z0-9_.]*\.dll", re.I)
_INSTALLER = re.compile(
    r"(?:(?:vc[_-]?redist|vcredist)[a-z0-9_.-]*\.(?:exe|msi|msm)|"
    r"microsoft[_.-]vc[0-9]+[_.-]crt[a-z0-9_.-]*\.msm)", re.I,
)


def basename(name: str) -> str:
    return PurePosixPath(name.replace("\\", "/")).name.casefold()


def is_crt_name(name: str) -> bool:
    return bool(_CRT_DLL.fullmatch(basename(name)))


def canonical_crt_name(name: str) -> str:
    return _HASH_SUFFIX.sub(".dll", basename(name))


def is_crt_alias(name: str) -> bool:
    return is_crt_name(name) and basename(name) != canonical_crt_name(name)


def is_v14_runtime(name: str) -> bool:
    canonical = canonical_crt_name(name)
    return bool(_V14.fullmatch(canonical)) and not re.search(r"140(?:_\d+)?d\.dll$", canonical, re.I)


def is_runtime_installer(name: str) -> bool:
    return bool(_INSTALLER.fullmatch(basename(name)))
