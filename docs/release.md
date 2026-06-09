# Release & Publish Guide

## 1) Preflight

```bash
.venv/bin/ruff check .
.venv/bin/mypy subscope
.venv/bin/pytest
.venv/bin/bandit -q -r subscope
.venv/bin/pip-audit
```

## 2) Build artifacts

```bash
rm -rf dist/
.venv/bin/python -m build
```

Expected output:
- `dist/subscope-<version>.tar.gz`
- `dist/subscope-<version>-py3-none-any.whl`

## 3) Validate package metadata

```bash
.venv/bin/python -m pip install twine
.venv/bin/twine check dist/*
```

## 4) Publish to TestPyPI (recommended first)

```bash
.venv/bin/twine upload --repository testpypi dist/*
```

## 5) Publish to PyPI

```bash
.venv/bin/twine upload dist/*
```

## 6) Post-publish smoke check

```bash
python -m venv /tmp/subscope-smoke
source /tmp/subscope-smoke/bin/activate
python -m pip install --upgrade pip
python -m pip install subscope
subscope --help
```
