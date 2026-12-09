#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "${BASH_SOURCE[0]}")/.."

# Use the tested Linux build baseline to preserve binary compatibility.
if [[ "$(uname -m)" != x86_64 || "$(getconf GNU_LIBC_VERSION)" != 'glibc 2.35' ]]; then
    echo 'Build on x86_64 Linux with glibc 2.35.' >&2
    exit 1
fi

export UV_PROJECT_ENVIRONMENT="$PWD/.venv-xft"
unset VIRTUAL_ENV
build_python="$HOME/.pyenv/versions/3.12.16/bin/python"
uv sync --locked --python "$build_python"
uv pip install --python .venv-xft/bin/python -r packaging/requirements-build-linux.txt

build_dir="$PWD/build/deploy"
rm -rf "$build_dir"
mkdir -p "$build_dir"
.venv-xft/bin/python -m nuitka packaging/MiLaS.py \
    --mode=standalone \
    --enable-plugin=tk-inter \
    --include-package-data=milas \
    --include-distribution-metadata=milas \
    --report="$build_dir/nuitka-report.xml" \
    --output-dir="$build_dir" \
    --output-filename=MiLaS.bin

printf '\nBuild output: %s/MiLaS.dist\nNot a release archive. Package and review separately before distribution.\n' "$build_dir"
