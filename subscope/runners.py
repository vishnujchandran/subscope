from __future__ import annotations

import logging
import shutil
import subprocess  # nosec B404
import tempfile
from collections.abc import Sequence
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass
from pathlib import Path

SUPPORTED_TOOLS: tuple[str, ...] = ("subfinder", "assetfinder", "amass")
MAX_STDOUT_BYTES = 2_000_000
MAX_STDERR_BYTES = 32_000

LoggerLike = logging.Logger | logging.LoggerAdapter[logging.Logger]


@dataclass(slots=True)
class ToolRunResult:
    tool: str
    attempted: bool
    succeeded: bool
    skipped_reason: str | None
    results: list[str]


def is_tool_installed(tool: str) -> bool:
    return shutil.which(tool) is not None


def resolve_tool_path(tool: str) -> str | None:
    path = shutil.which(tool)
    if not path:
        return None
    return str(Path(path).resolve())


def _build_command(tool: str, domain: str, tool_path: str) -> list[str]:
    if tool == "subfinder":
        return [tool_path, "-silent", "-d", domain]
    if tool == "assetfinder":
        return [tool_path, "--subs-only", domain]
    if tool == "amass":
        return [tool_path, "enum", "-passive", "-d", domain]
    raise ValueError(f"unsupported tool: {tool}")


def _stderr_snippet(raw: str, limit: int = 200) -> str:
    condensed = " ".join(raw.split())
    if not condensed:
        return ""
    if len(condensed) <= limit:
        return condensed
    return f"{condensed[:limit]}..."


def _decode_limited(raw: bytes, limit: int) -> str:
    limited = raw[: limit + 1]
    decoded = limited[:limit].decode("utf-8", errors="replace")
    if len(limited) > limit:
        return f"{decoded}\n...truncated..."
    return decoded


def run_tool(
    tool: str,
    domain: str,
    timeout: int,
    logger: LoggerLike,
    tool_path: str | None = None,
) -> ToolRunResult:
    if tool_path is None:
        if not is_tool_installed(tool):
            logger.warning("tool=%s status=skipped reason=not_installed", tool)
            return ToolRunResult(
                tool=tool,
                attempted=False,
                succeeded=False,
                skipped_reason="not_installed",
                results=[],
            )
        tool_path = resolve_tool_path(tool) or tool

    command = _build_command(tool, domain, tool_path)
    logger.info("tool=%s status=starting path=%s", tool, tool_path)

    with tempfile.TemporaryFile(mode="w+b") as stdout_file, tempfile.TemporaryFile(
        mode="w+b"
    ) as stderr_file:
        try:
            completed = subprocess.run(  # nosec B603
                command,
                stdout=stdout_file,
                stderr=stderr_file,
                timeout=timeout,
                check=False,
            )
        except subprocess.TimeoutExpired:
            stderr_file.seek(0)
            stderr = _stderr_snippet(_decode_limited(stderr_file.read(), MAX_STDERR_BYTES))
            if stderr:
                logger.warning(
                    "tool=%s status=failed reason=timeout timeout=%ss stderr=%s",
                    tool,
                    timeout,
                    stderr,
                )
            else:
                logger.warning(
                    "tool=%s status=failed reason=timeout timeout=%ss",
                    tool,
                    timeout,
                )
            return ToolRunResult(
                tool=tool,
                attempted=True,
                succeeded=False,
                skipped_reason="timeout",
                results=[],
            )
        except OSError as exc:
            logger.warning("tool=%s status=failed reason=os_error detail=%s", tool, exc)
            return ToolRunResult(
                tool=tool,
                attempted=True,
                succeeded=False,
                skipped_reason="os_error",
                results=[],
            )

        stdout_file.seek(0)
        stderr_file.seek(0)
        stdout_text = _decode_limited(stdout_file.read(), MAX_STDOUT_BYTES)
        stderr_text = _decode_limited(stderr_file.read(), MAX_STDERR_BYTES)

    results = [line.strip() for line in stdout_text.splitlines() if line.strip()]
    if completed.returncode != 0:
        stderr = _stderr_snippet(stderr_text)
        if stderr:
            logger.warning(
                "tool=%s status=failed returncode=%s stderr=%s",
                tool,
                completed.returncode,
                stderr,
            )
        else:
            logger.warning("tool=%s status=failed returncode=%s", tool, completed.returncode)
        return ToolRunResult(
            tool=tool,
            attempted=True,
            succeeded=False,
            skipped_reason=f"returncode_{completed.returncode}",
            results=results,
        )

    logger.info("tool=%s status=ok results=%s", tool, len(results))
    return ToolRunResult(
        tool=tool,
        attempted=True,
        succeeded=True,
        skipped_reason=None,
        results=results,
    )


def run_selected_tools(
    tools: Sequence[str],
    domain: str,
    timeout: int,
    logger: LoggerLike,
    max_workers: int | None = None,
) -> dict[str, ToolRunResult]:
    if not tools:
        return {}

    resolved_paths = {tool: resolve_tool_path(tool) for tool in tools}
    for tool, path in resolved_paths.items():
        if path:
            logger.info("tool=%s binary=%s", tool, path)
        else:
            logger.warning("tool=%s status=skipped reason=not_installed", tool)

    worker_count = max_workers or len(tools)
    worker_count = max(1, min(worker_count, len(tools)))

    output: dict[str, ToolRunResult] = {}
    with ThreadPoolExecutor(max_workers=worker_count) as executor:
        futures = {
            executor.submit(
                run_tool,
                tool=tool,
                domain=domain,
                timeout=timeout,
                logger=logger,
                tool_path=resolved_paths.get(tool),
            ): tool
            for tool in tools
        }
        for future in as_completed(futures):
            tool = futures[future]
            output[tool] = future.result()

    return {tool: output[tool] for tool in tools if tool in output}
