#!/usr/bin/env python3
"""Rewrite NumPy's wheel-specific CRT imports, then exclude all CRT payloads.

The application relies on the centrally installed x64 Visual C++ runtime.
No Microsoft runtime file is copied, modified or distributed by this step.
"""

from __future__ import annotations

import argparse
import hashlib
import importlib.util
import importlib.metadata
import json
import re
import os
import subprocess
import sys
from pathlib import Path, PurePosixPath


from windows_runtime_policy import (
    basename, canonical_crt_name, is_crt_alias, is_crt_name, is_runtime_installer,
    is_v14_runtime,
)

HASHED_MSVCP = re.compile(r"msvcp140-[0-9a-f]{32}\.dll", re.I)


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _dependencies(path: Path, dumpbin: str) -> list[str]:
    result = subprocess.run(
        [dumpbin, "/nologo", "/dependents", str(path)],
        check=True, capture_output=True, text=True, errors="replace",
    )
    dependencies = re.findall(
        r"(?im)^\s*(?:DLL Name:\s*)?([A-Za-z0-9_.+-]+\.dll)\s*$",
        result.stdout,
    )
    return dependencies


def _stager_module():
    script = Path(__file__).with_name("stage_release_licenses.py")
    spec = importlib.util.spec_from_file_location("milas_release_stager", script)
    if spec is None or spec.loader is None:
        raise RuntimeError("Could not load release license staging helpers")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def _numpy_record_entry(executable: Path, dist_dir: Path) -> dict[str, str]:
    """Resolve a Nuitka-staged extension to its exact NumPy wheel RECORD file."""
    distribution = importlib.metadata.distribution("numpy")
    relative = PurePosixPath(executable.relative_to(dist_dir).as_posix())
    matches = []
    for record in distribution.files or ():
        record_path = PurePosixPath(record.as_posix().replace("\\", "/"))
        if (
            record_path.parent != relative.parent
            or record_path.suffix.casefold() != relative.suffix.casefold()
            or not record_path.name.casefold().startswith(relative.stem.casefold() + ".")
        ):
            continue
        source = Path(distribution.locate_file(record))
        if not source.is_file():
            continue
        source_hash = sha256_file(source)
        if source_hash == sha256_file(executable):
            matches.append((record_path.as_posix(), source_hash))
    if len(matches) != 1:
        raise RuntimeError(
            f"Expected one exact NumPy RECORD match for {relative}, found {len(matches)}"
        )
    record_entry, source_hash = matches[0]
    return {
        "distribution": "numpy",
        "version": distribution.version,
        "record_entry": record_entry,
        "source_sha256": source_hash,
    }


def _verify_system_crt(stager, name: str, removed: Path | None = None) -> None:
    """Use the x64 Windows system directory, never a build-tool PATH fallback."""
    system = Path(os.environ["SystemRoot"]) / "System32" / name
    if not system.is_file():
        raise RuntimeError(f"Install the latest Microsoft Visual C++ Redistributable (x64): missing {name}")
    if removed is not None:
        source_version = stager._windows_file_product_version(removed)
        system_version = stager._windows_file_product_version(system)
        def version(value):
            if not value or not re.fullmatch(r"\d+(?:\.\d+){2,3}", value):
                raise RuntimeError(f"Could not verify CRT ProductVersion for {name}: {value!r}")
            parts = tuple(map(int, value.split(".")))
            return parts + (0,) * (4 - len(parts))
        if version(system_version) < version(source_version):
            raise RuntimeError(f"System {name} {system_version} is older than staged {source_version}; update the x64 redistributable")


def prepare(
    dist_dir: Path,
    manifest_path: Path,
    dumpbin: str = "dumpbin.exe",
    delvewheel: str = "delvewheel.exe",
) -> dict[str, object]:
    """Preserve NumPy wheel provenance and reject app-local CRT distribution."""
    dist_dir = dist_dir.resolve(strict=True)
    stager = _stager_module()
    native = stager.native_payload_files(dist_dir)
    if not native:
        raise RuntimeError("No native payloads found in Windows deployment")
    excluded = {}
    for path in native:
        original = stager._windows_file_original_filename(path) or ""
        if is_runtime_installer(path.name) or is_runtime_installer(original):
            raise RuntimeError(f"Microsoft runtime installer must not be bundled: {path.name}")
        if is_crt_name(path.name) or is_crt_name(original):
            canonical = canonical_crt_name(original if is_crt_name(original) else path.name)
            if is_v14_runtime(canonical):
                _verify_system_crt(stager, canonical, path)
            excluded[path] = canonical
    for path in dist_dir.rglob("*"):
        if path.is_file() and is_runtime_installer(path.name):
            raise RuntimeError(f"Microsoft runtime installer must not be bundled: {path.name}")
    remaining_native = [path for path in native if path not in excluded]
    rewrites: list[tuple[Path, str]] = []
    for executable in remaining_native:
        for dependency in _dependencies(executable, dumpbin):
            found = HASHED_MSVCP.fullmatch(dependency.strip())
            if found:
                rewrites.append((executable, dependency.strip()))
    if not rewrites:
        raise RuntimeError(
            "No hash-named msvcp140.dll imports were found; refusing to replace the NumPy CRT blindly"
        )

    old_names = sorted({old for _path, old in rewrites}, key=str.casefold)
    if len(old_names) != 1:
        raise RuntimeError(
            "NumPy payload imports multiple hash-named msvcp140 DLLs: "
            + ", ".join(old_names)
        )
    old_name = old_names[0]
    numpy_patch_records = []
    for executable in sorted({path for path, _old in rewrites}):
        if not executable.relative_to(dist_dir).as_posix().casefold().startswith("numpy/"):
            raise RuntimeError(
                "The hash-named msvcp140 import is outside NumPy; refusing to rewrite "
                + executable.relative_to(dist_dir).as_posix()
            )
        record_info = _numpy_record_entry(executable, dist_dir)
        source_digest = sha256_file(executable)
        if record_info["source_sha256"] != source_digest:
            raise RuntimeError(
                f"NumPy extension does not match its wheel RECORD entry: "
                f"{executable.relative_to(dist_dir).as_posix()}"
            )
        numpy_patch_records.append({
            "archive_path": executable.relative_to(dist_dir).as_posix(),
            **record_info,
            "old_import": old_name,
            "new_import": "msvcp140.dll",
        })
    old_dlls = [path for path in excluded if basename(path.name) == basename(old_name)]
    if len(old_dlls) != 1:
        raise RuntimeError(f"Expected exactly one bundled {old_name}, found {len(old_dlls)}")

    for executable, old in rewrites:
        subprocess.run(
            [delvewheel, "replace-needed", str(executable), "-change", old, "msvcp140.dll"],
            check=True, capture_output=True, text=True, errors="replace",
        )

    # Verify all remaining native imports, including any removed DLL's alias.
    removed_aliases = {basename(path.name) for path, canonical in excluded.items()
                       if basename(path.name) != canonical}
    for executable in remaining_native:
        dependencies = _dependencies(executable, dumpbin)
        aliases = [dep for dep in dependencies if is_crt_alias(dep) or basename(dep) in removed_aliases]
        if aliases:
            raise RuntimeError(f"CRT alias import remains in {executable.relative_to(dist_dir)}: " + ", ".join(aliases))
        for dependency in dependencies:
            if is_v14_runtime(dependency):
                _verify_system_crt(stager, basename(dependency))
            elif is_crt_name(dependency) and not (
                basename(dependency) in {"msvcrt.dll", "msvcp_win.dll", "ucrtbase.dll"}
                or basename(dependency).startswith("api-ms-win-crt-")
            ):
                raise RuntimeError(f"Unexpected non-v14 or debug CRT dependency in {executable.name}: {dependency}")
    for executable, _old in rewrites:
        if not any(basename(dep) == "msvcp140.dll" for dep in _dependencies(executable, dumpbin)):
            raise RuntimeError(f"Import-table rewrite did not produce msvcp140.dll in {executable.name}")

    for entry in numpy_patch_records:
        patched_file = dist_dir / PurePosixPath(entry["archive_path"])
        entry["patched_sha256"] = sha256_file(patched_file)
        if entry["patched_sha256"] == entry["source_sha256"]:
            raise RuntimeError(
                f"NumPy extension hash did not change after import-table rewrite: {entry['archive_path']}"
            )

    # A retained delvewheel load-order manifest must not load a removed alias.
    for path in dist_dir.rglob(".load-order*"):
        if path.is_file():
            for line in path.read_text(encoding="utf-8").splitlines():
                if basename(line.strip()) in removed_aliases or is_crt_name(line.strip()):
                    raise RuntimeError(f"CRT reference remains in {path.name}: {line}")

    for path in excluded:
        path.unlink()
    leftovers = [path.relative_to(dist_dir).as_posix() for path in stager.native_payload_files(dist_dir)
                 if is_crt_name(path.name) or is_crt_name(stager._windows_file_original_filename(path) or "")]
    if leftovers:
        raise RuntimeError("Microsoft CRT payloads remain: " + ", ".join(leftovers))

    manifest_path.parent.mkdir(parents=True, exist_ok=True)
    manifest = {
        "numpy_patched_modules": numpy_patch_records,
        "checked_payloads": {path.relative_to(dist_dir).as_posix(): sha256_file(path)
                             for path in remaining_native},
    }
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(f"Excluded {len(excluded)} app-local CRT DLL(s); using the Windows system runtime.")
    return manifest


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("dist_dir", type=Path)
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--dumpbin", default="dumpbin.exe")
    parser.add_argument("--delvewheel", default="delvewheel.exe")
    args = parser.parse_args()
    prepared = prepare(args.dist_dir, args.manifest, args.dumpbin, args.delvewheel)
    print(f"Verified {len(prepared['numpy_patched_modules'])} NumPy import rewrite(s).")


if __name__ == "__main__":
    main()
