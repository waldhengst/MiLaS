"""Regression tests for the pinned, independently built Windows zlib payload."""
import hashlib
import json
from pathlib import Path
import sys
import zipfile

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "packaging"))
import windows_zlib_policy as policy
import verify_release_archive as validator
import stage_release_licenses as stager
import prepare_windows_zlib as builder


def digest(data):
    return hashlib.sha256(data).hexdigest()


@pytest.fixture
def evidence(monkeypatch):
    source = b"fixture pinned upstream source"
    notice = (ROOT / "packaging/licenses/zlib-1.4-LICENSE.txt").read_bytes()
    dll, tcl, original = b"MZ replacement fixture", b"MZ Tcl fixture", b"MZ original fixture"
    # The fixture is not upstream source; use its own pinned hash only here.
    monkeypatch.setattr(policy, "SOURCE_SHA256", digest(source))
    record = {
        "version": "1.4", "source_url": policy.SOURCE_URL,
        "source_sha256": digest(source), "build_command": policy.BUILD_COMMAND,
        "architecture": "x64", "dll_sha256": digest(dll), "tcl_sha256": digest(tcl),
        "original_dll_sha256": digest(original), "original_dll_version": "1.3.1",
        "required_exports": ["deflate", "inflate", "zlibVersion"],
        "msvc_toolset": "14.51.36231", "system_vcruntime140_version": "14.51.36247.0",
        "dynamic_example_test": "passed", "tcl_roundtrip_test": "passed",
        "loaded_zlib_version": "1.4",
    }
    return record, {policy.SOURCE_PATH: source, policy.LICENSE_PATH: notice,
                    policy.DLL_PATH: dll, policy.TCL_PATH: tcl}, original


def test_pinned_zlib_source_and_license_policy():
    assert policy.SOURCE_SHA256 == "38bc7ed1c8ac3c870a159623deacf74a46c393ae1ad23f1dca1ed8e272deb058"
    assert policy.license_digest((ROOT / "packaging/licenses/zlib-1.4-LICENSE.txt").read_bytes()) == policy.LICENSE_SHA256
    assert policy.license_digest(b"line\r\n") == policy.license_digest(b"line\n")


def check_record(record, payloads):
    policy.validate_evidence(record,
        source_hash=digest(payloads[policy.SOURCE_PATH]),
        dll_hash=digest(payloads[policy.DLL_PATH]),
        tcl_hash=digest(payloads[policy.TCL_PATH]),
        notice_hash=policy.license_digest(payloads[policy.LICENSE_PATH]))


@pytest.mark.parametrize("field,value", [
    ("version", "1.3.1"), ("loaded_zlib_version", "1.3.1"),
    ("architecture", "x86"), ("source_sha256", "0" * 64),
    ("dll_sha256", "0" * 64), ("tcl_sha256", "0" * 64),
    ("original_dll_sha256", "not-a-hash"), ("original_dll_version", "unknown"),
    ("required_exports", ["inflate"]), ("required_exports", ["deflate", "inflate", {}]),
    ("dynamic_example_test", "failed"), ("tcl_roundtrip_test", "failed"),
    ("msvc_toolset", "not-a-version"), ("system_vcruntime140_version", "14.40.0.0"),
    ("source_url", "https://example.invalid/zlib.zip"),
])
def test_evidence_rejects_bad_fields(evidence, field, value):
    record, payloads, _ = evidence
    check_record(record, payloads)
    record[field] = value
    with pytest.raises(RuntimeError):
        check_record(record, payloads)


def test_stager_matches_original_selected_python(evidence, tmp_path, monkeypatch):
    record, payloads, original = evidence
    release = tmp_path / "release"
    base = tmp_path / "python"
    (base / "DLLs").mkdir(parents=True)
    (base / "DLLs" / policy.DLL_PATH).write_bytes(original)
    (base / "DLLs" / policy.TCL_PATH).write_bytes(payloads[policy.TCL_PATH])
    monkeypatch.setattr(stager.sys, "base_prefix", str(base))
    for relative, data in payloads.items():
        p = release / relative
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(data)
    (release / policy.MANIFEST_PATH).write_text(json.dumps(record), encoding="utf-8")
    provenance = stager._built_zlib_provenance(release, release / "LICENSES")
    assert provenance.component == policy.COMPONENT
    assert provenance.version == "1.4"
    assert provenance.evidence == policy.evidence_text(record)
    (base / "DLLs" / policy.DLL_PATH).write_bytes(b"different source")
    with pytest.raises(RuntimeError, match="selected CPython"):
        stager._built_zlib_provenance(release, release / "LICENSES")


@pytest.mark.parametrize("tamper", [None, "source", "dll", "tcl", "notice", "manifest", "row", "missing", "extra", "old_version", "all_missing"])
def test_archive_zlib_evidence_is_fail_closed(evidence, tmp_path, tamper):
    record, payloads, _ = evidence
    root = "MiLaS-windows-x64"
    archive = tmp_path / "test.zip"
    rows = {policy.DLL_PATH: (policy.DLL_PATH, policy.COMPONENT, policy.VERSION, "zlib License",
        "; ".join((policy.LICENSE_PATH, policy.SOURCE_PATH, policy.MANIFEST_PATH)),
        policy.evidence_text(record))}
    if tamper in {"source", "dll", "tcl", "notice"}:
        path = {"source": policy.SOURCE_PATH, "dll": policy.DLL_PATH,
                "tcl": policy.TCL_PATH, "notice": policy.LICENSE_PATH}[tamper]
        payloads[path] += b"changed"
    if tamper == "manifest":
        record["loaded_zlib_version"] = "1.3.1"
    payloads[policy.MANIFEST_PATH] = json.dumps(record).encode()
    if tamper == "row":
        rows.clear()
    if tamper == "old_version":
        rows[policy.DLL_PATH] = (policy.DLL_PATH, "zlib", "1.3.1", "zlib License", policy.LICENSE_PATH, "old DLL")
    if tamper == "missing":
        del payloads[policy.MANIFEST_PATH]
    if tamper == "extra":
        payloads["nested/zlib1.dll"] = b"MZ duplicate"
    if tamper == "all_missing":
        for path in (policy.DLL_PATH, policy.TCL_PATH, policy.MANIFEST_PATH):
            del payloads[path]
    with zipfile.ZipFile(archive, "w") as handle:
        for path, data in payloads.items():
            handle.writestr(f"{root}/{path}", data)
    native = {p for p in payloads if p.endswith(".dll")}
    errors = []
    validator._validate_windows_zlib(archive, root, native, rows, validator.archive_members(archive), errors)
    assert bool(errors) == (tamper is not None), errors


def test_builder_import_and_export_check_handles_delayed_imports():
    from types import SimpleNamespace as NS
    pe = NS(DIRECTORY_ENTRY_IMPORT=[NS(dll=b'ZLIB1.DLL', imports=[NS(name=b'inflate')])],
            DIRECTORY_ENTRY_DELAY_IMPORT=[NS(dll=b'zlib1.dll', imports=[NS(name=b'deflate')]),
                                          NS(dll=b'other.dll', imports=[NS(name=b'other')])],
            DIRECTORY_ENTRY_EXPORT=NS(symbols=[NS(name=b'inflate'), NS(name=b'deflate'), NS(name=None)]))
    assert builder._imports(pe, "zlib1.dll") == {"inflate", "deflate"}
    assert builder._exports(pe) == {"inflate", "deflate"}
    pe.DIRECTORY_ENTRY_IMPORT[0].imports[0].name = None
    with pytest.raises(RuntimeError, match="ordinal"):
        builder._imports(pe, "zlib1.dll")


@pytest.mark.parametrize("root_key", ["SYSTEMROOT", "SystemRoot", "systemroot"])
def test_system_only_env_normalizes_windows_keys(monkeypatch, root_key):
    original = {root_key: r"C:\Windows", "Path": "compiler-bin",
                "PythonHome": "foreign-python", "pythonpath": "foreign-modules",
                "Tcl_Library": "foreign-tcl", "TK_LIBRARY": "foreign-tk",
                "TEMP": "neutral-temp"}
    monkeypatch.setattr(builder.os, "environ", original)
    env = builder._system_only_env()
    assert env == {"SYSTEMROOT": r"C:\Windows", "TEMP": "neutral-temp",
                   "PATH": str(Path(r"C:\Windows") / "System32") + r";C:\Windows"}
    assert original["Path"] == "compiler-bin"


def test_system_only_env_rejects_missing_systemroot(monkeypatch):
    monkeypatch.setattr(builder.os, "environ", {"PATH": "compiler-bin"})
    with pytest.raises(RuntimeError, match="SYSTEMROOT"):
        builder._system_only_env()


def test_probe_uses_system_only_env(monkeypatch):
    monkeypatch.setattr(builder.os, "environ", {"SYSTEMROOT": r"C:\Windows", "PATH": "compiler-bin"})
    def check_output(command, **kwargs):
        assert command == ["python.exe", "-I", "-c", "code", "arg"]
        assert kwargs["env"] == builder._system_only_env()
        assert kwargs["timeout"] == 60 and kwargs["text"] is True
        return "1.4\n"
    monkeypatch.setattr(builder.subprocess, "check_output", check_output)
    assert builder._probe(Path("python.exe"), "code", "arg") == "1.4"


def test_local_source_is_verified_without_network(tmp_path, monkeypatch):
    payload = b"pinned fixture"
    local = tmp_path / "local.zip"
    local.write_bytes(payload)
    monkeypatch.setenv("MILAS_ZLIB_SOURCE_ARCHIVE", str(local))
    monkeypatch.setattr(builder, "SOURCE_SHA256", digest(payload))
    monkeypatch.setattr(builder.urllib.request, "urlopen", lambda *a, **k: pytest.fail("unexpected download"))
    dest = tmp_path / "staged.zip"
    builder._stage_source(dest)
    assert dest.read_bytes() == payload


@pytest.mark.parametrize("kind,match", [("corrupt", "checksum"), ("oversize", "size limit"),
                                        ("missing", "Cannot read"), ("empty", "is empty")])
def test_invalid_local_source_fails_without_network(tmp_path, monkeypatch, kind, match):
    local = tmp_path / "local.zip"
    if kind == "corrupt":
        local.write_bytes(b"corrupt fixture")
    elif kind == "oversize":
        with local.open("wb") as handle:
            handle.truncate(16 * 1024 * 1024 + 1)
    monkeypatch.setenv("MILAS_ZLIB_SOURCE_ARCHIVE", "" if kind == "empty" else str(local))
    monkeypatch.setattr(builder.urllib.request, "urlopen", lambda *a, **k: pytest.fail("unexpected download"))
    with pytest.raises(RuntimeError, match=match):
        builder._stage_source(tmp_path / "staged.zip")


def test_default_source_download_is_verified(tmp_path, monkeypatch):
    from io import BytesIO
    payload = b"pinned fixture"
    monkeypatch.delenv("MILAS_ZLIB_SOURCE_ARCHIVE", raising=False)
    monkeypatch.setattr(builder, "SOURCE_SHA256", digest(payload))
    def download(url, timeout):
        assert url == builder.SOURCE_URL and timeout == 60
        return BytesIO(payload)
    monkeypatch.setattr(builder.urllib.request, "urlopen", download)
    dest = tmp_path / "staged.zip"
    builder._stage_source(dest)
    assert dest.read_bytes() == payload
    monkeypatch.setattr(builder, "SOURCE_SHA256", "0" * 64)
    with pytest.raises(RuntimeError, match="checksum"):
        builder._stage_source(dest)


def test_download_failure_suggests_local_source(tmp_path, monkeypatch):
    from http.client import RemoteDisconnected
    monkeypatch.delenv("MILAS_ZLIB_SOURCE_ARCHIVE", raising=False)
    def download(*args, **kwargs):
        raise RemoteDisconnected("connection closed")
    monkeypatch.setattr(builder.urllib.request, "urlopen", download)
    with pytest.raises(RuntimeError, match="MILAS_ZLIB_SOURCE_ARCHIVE"):
        builder._stage_source(tmp_path / "staged.zip")


def test_build_scripts_replace_zlib_before_crt_and_normalize_tar_owner():
    windows = (ROOT / "packaging/build-windows.ps1").read_text()
    assert windows.index("prepare_windows_zlib.py") < windows.index("prepare_windows_crt.py") < windows.index("stage_release_licenses.py")
    assert "SOURCE\\ZLIB-BUILD.json" in windows and "SOURCE\\zlib14.zip" in windows
    linux = (ROOT / "packaging/build-linux.sh").read_text()
    assert "tar --owner=0 --group=0 --numeric-owner" in linux
