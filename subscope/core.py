from __future__ import annotations

import logging
from collections.abc import Iterable, Sequence
from datetime import UTC, datetime
from pathlib import Path
from time import perf_counter

from .models import RunStats
from .output import (
    append_run_history,
    ensure_output_dir,
    update_latest_snapshot,
    write_domain_dashboard,
    write_stats_json,
    write_stats_markdown,
    write_subdomains,
)
from .runners import SUPPORTED_TOOLS, run_selected_tools
from .validators import normalize_domain, validate_domain

LoggerLike = logging.Logger | logging.LoggerAdapter[logging.Logger]


def normalize_and_dedupe(results: Iterable[str], target_domain: str) -> list[str]:
    deduped: set[str] = set()
    for item in results:
        candidate = normalize_domain(item)
        if not candidate:
            continue
        try:
            candidate = validate_domain(candidate)
        except ValueError:
            continue
        if candidate == target_domain or candidate.endswith(f".{target_domain}"):
            deduped.add(candidate)
    return sorted(deduped)


def resolve_tools(tools_arg: str | None) -> list[str]:
    if not tools_arg:
        return list(SUPPORTED_TOOLS)

    selected = [token.strip().lower() for token in tools_arg.split(",") if token.strip()]
    unknown = [tool for tool in selected if tool not in SUPPORTED_TOOLS]
    if unknown:
        raise ValueError(f"unknown tools requested: {', '.join(unknown)}")
    if not selected:
        raise ValueError("at least one tool must be selected")

    deduped: list[str] = []
    seen: set[str] = set()
    for tool in selected:
        if tool not in seen:
            seen.add(tool)
            deduped.append(tool)
    return deduped


def run_enumeration(
    domain: str,
    out_dir: Path,
    timeout: int,
    tools: Sequence[str],
    emit_json: bool,
    run_id: str,
    logger: LoggerLike,
    workers: int = 3,
) -> RunStats:
    target_domain = validate_domain(domain)
    if timeout <= 0:
        raise ValueError("timeout must be > 0")
    if workers <= 0:
        raise ValueError("workers must be > 0")

    start = perf_counter()
    ensure_output_dir(out_dir)
    domain_output_dir = out_dir / target_domain
    ensure_output_dir(domain_output_dir)
    run_output_dir = domain_output_dir / run_id
    ensure_output_dir(run_output_dir)

    tool_results = run_selected_tools(
        tools=tools,
        domain=target_domain,
        timeout=timeout,
        logger=logger,
        max_workers=workers,
    )

    raw_results: list[str] = []
    attempted: list[str] = []
    succeeded: list[str] = []
    skipped: dict[str, str] = {}

    for tool, result in tool_results.items():
        raw_results.extend(result.results)
        if result.attempted:
            attempted.append(tool)
        if result.succeeded:
            succeeded.append(tool)
        if result.skipped_reason:
            skipped[tool] = result.skipped_reason

    final_results = normalize_and_dedupe(raw_results, target_domain)

    status = "failure"
    if succeeded and len(succeeded) == len(tools):
        status = "success"
    elif succeeded:
        status = "partial"

    stats = RunStats(
        target_domain=target_domain,
        tools_selected=list(tools),
        tools_attempted=attempted,
        tools_succeeded=succeeded,
        tools_skipped=skipped,
        total_raw_results=len(raw_results),
        unique_results=len(final_results),
        duration_seconds=perf_counter() - start,
        timestamp_utc=datetime.now(UTC).isoformat(),
        run_id=run_id,
        status=status,
    )

    write_subdomains(run_output_dir / "subdomains.txt", final_results)
    write_stats_markdown(run_output_dir / "stats.md", stats)
    if emit_json:
        write_stats_json(run_output_dir / "stats.json", stats)

    update_latest_snapshot(domain_output_dir, run_output_dir, emit_json=emit_json)
    append_run_history(domain_output_dir, stats)
    write_domain_dashboard(domain_output_dir, stats.target_domain)

    return stats
