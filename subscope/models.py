from __future__ import annotations

from dataclasses import asdict, dataclass, field


@dataclass(slots=True)
class RunStats:
    target_domain: str
    tools_selected: list[str]
    tools_attempted: list[str]
    tools_succeeded: list[str]
    tools_skipped: dict[str, str] = field(default_factory=dict)
    total_raw_results: int = 0
    unique_results: int = 0
    duration_seconds: float = 0.0
    timestamp_utc: str = ""
    run_id: str = ""
    status: str = "unknown"

    def to_dict(self) -> dict[str, object]:
        return asdict(self)
