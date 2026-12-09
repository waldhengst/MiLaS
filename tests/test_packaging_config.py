import ast
import tomllib
from pathlib import Path


ROOT = Path(__file__).parents[1]


def test_runtime_project_uses_tkinter_tkagg_without_qt_dependencies():
    project = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    dependencies = project["project"]["dependencies"]
    assert not any("pyside" in item.lower() or "pyqt" in item.lower() for item in dependencies)

    app_source = (ROOT / "src" / "milas" / "app.py").read_text(encoding="utf-8")
    tree = ast.parse(app_source)
    imported = {
        alias.name
        for node in ast.walk(tree)
        if isinstance(node, ast.Import)
        for alias in node.names
    }
    imported.update(
        node.module
        for node in ast.walk(tree)
        if isinstance(node, ast.ImportFrom) and node.module
    )
    assert "tkinter" in imported
    assert "matplotlib.backends.backend_tkagg" in imported
    assert "matplotlib.backends.backend_qtagg" not in imported
    assert not any("PySide6" in item or item.startswith("PyQt") for item in imported)
    assert 'matplotlib.use("TkAgg")' in app_source


def test_native_builds_use_current_nuitka_tk_inter_configuration():
    linux = (ROOT / "packaging" / "build-linux.sh").read_text(encoding="utf-8")
    windows = (ROOT / "packaging" / "build-windows.ps1").read_text(encoding="utf-8")
    for script in (linux, windows):
        assert "--mode=standalone" in script
        assert "--enable-plugin=tk-inter" in script
        assert "--enable-plugin=numpy" not in script
        assert "--include-package-data=milas" in script
        assert "--include-package-data=matplotlib" not in script
        assert "pyside6-deploy" not in script.lower()
        assert "--enable-plugin=pyside6" not in script.lower()

    assert not (ROOT / "packaging" / "pysidedeploy.spec").exists()
