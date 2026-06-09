from __future__ import annotations

import re

_DOMAIN_RE = re.compile(
    r"^(?=.{1,253}$)(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z]{2,63}$"
)


class DomainValidationError(ValueError):
    """Raised when a domain is invalid."""


def normalize_domain(candidate: str) -> str:
    normalized = candidate.strip().lower().rstrip(".")
    if normalized.startswith("*."):
        normalized = normalized[2:]
    return normalized


def is_valid_domain(candidate: str) -> bool:
    return bool(_DOMAIN_RE.match(candidate))


def validate_domain(candidate: str) -> str:
    normalized = normalize_domain(candidate)
    if not is_valid_domain(normalized):
        raise DomainValidationError(f"invalid domain: {candidate}")
    return normalized
