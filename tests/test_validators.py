import pytest

from subscope.validators import DomainValidationError, normalize_domain, validate_domain


@pytest.mark.parametrize(
    "raw,expected",
    [
        ("Example.COM", "example.com"),
        ("*.Api.Example.com", "api.example.com"),
        ("example.com.", "example.com"),
    ],
)
def test_normalize_domain(raw: str, expected: str) -> None:
    assert normalize_domain(raw) == expected


@pytest.mark.parametrize("domain", ["example.com", "a.b.co", "sub.example.org"])
def test_validate_domain_ok(domain: str) -> None:
    assert validate_domain(domain) == domain


@pytest.mark.parametrize("domain", ["localhost", "exa_mple.com", "-bad.com", "", "*.bad"])
def test_validate_domain_invalid(domain: str) -> None:
    with pytest.raises(DomainValidationError):
        validate_domain(domain)
