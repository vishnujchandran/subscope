import pytest

from subscope.core import normalize_and_dedupe, resolve_tools


def test_normalize_and_dedupe_filters_and_sorts() -> None:
    raw = [
        "API.Example.com",
        "*.api.example.com",
        "bad_domain",
        "other.com",
        "z.example.com",
        "a.example.com",
        "example.com",
    ]

    got = normalize_and_dedupe(raw, "example.com")

    assert got == ["a.example.com", "api.example.com", "example.com", "z.example.com"]


def test_resolve_tools_dedupes_preserve_order() -> None:
    assert resolve_tools("subfinder,assetfinder,subfinder,amass") == ["subfinder", "assetfinder", "amass"]


def test_resolve_tools_unknown_raises() -> None:
    with pytest.raises(ValueError, match="unknown tools requested"):
        resolve_tools("subfinder,unknown")
