import tomllib
from pathlib import Path
from types import SimpleNamespace

import pytest
from milas import app

ROOT = Path(__file__).resolve().parents[1]


@pytest.mark.parametrize("keysym,expected", [
    ("Prior", 60), ("Page_Up", 60), ("Next", 40), ("Page_Down", 40),
])
def test_page_key_aliases(keysym, expected):
    slider = SimpleNamespace(get=lambda: 50, set=lambda value: values.append(value))
    values = []
    assert app.ParameterSlider._key_change(slider, SimpleNamespace(keysym=keysym)) == "break"
    assert values == [expected]


def test_application_version_from_metadata(monkeypatch):
    monkeypatch.setattr(app, "version", lambda name: "1.2.3")
    assert app.application_version() == "1.2.3"


def test_application_version_from_source_checkout(monkeypatch):
    def missing(name):
        raise app.PackageNotFoundError(name)
    monkeypatch.setattr(app, "version", missing)
    project = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    assert app.application_version() == project["project"]["version"]


def test_window_icon_resolutions():
    from PIL import Image

    assets = ROOT / "src" / "milas" / "assets"
    for size in (256, *app.WINDOW_ICON_SIZES):
        filename = "icon.png" if size == 256 else f"icon-{size}.png"
        with Image.open(assets / filename) as icon:
            assert icon.size == (size, size)
            assert icon.mode == "RGBA"
    with Image.open(ROOT / "packaging" / "MiLaS.ico") as icon:
        assert {(16, 16), (24, 24), (32, 32), (48, 48), (256, 256)} <= icon.ico.sizes()
