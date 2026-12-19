#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
if command -v uv >/dev/null; then uv venv --allow-existing; uv pip install -r pyproject.toml; else python3 -m venv .venv; .venv/bin/python -m pip install 'PySide6>=6.8,<7'; fi
