from pathlib import Path

import pytest

from subscope.core import run_enumeration
from subscope.runners import ToolRunResult


class _Logger:
    def info(self, *args, **kwargs):
        return None

    def warning(self, *args, **kwargs):
        return None

    def error(self, *args, **kwargs):
        return None


def test_run_enumeration_timeout_must_be_positive(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="timeout must be > 0"):
        run_enumeration(
            domain="example.com",
            out_dir=tmp_path,
            timeout=0,
            tools=["subfinder"],
            emit_json=False,
            run_id="run123",
            logger=_Logger(),
        )


def test_run_enumeration_workers_must_be_positive(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="workers must be > 0"):
        run_enumeration(
            domain="example.com",
            out_dir=tmp_path,
            timeout=120,
            tools=["subfinder"],
            emit_json=False,
            run_id="run123",
            logger=_Logger(),
            workers=0,
        )


def test_run_enumeration_status_failure_when_no_tools_succeed(monkeypatch, tmp_path: Path) -> None:
    def fake_run_selected_tools(tools, domain, timeout, logger, max_workers):
        return {
            "amass": ToolRunResult(
                tool="amass",
                attempted=True,
                succeeded=False,
                skipped_reason="returncode_1",
                results=[],
            )
        }

    monkeypatch.setattr("subscope.core.run_selected_tools", fake_run_selected_tools)

    stats = run_enumeration(
        domain="example.com",
        out_dir=tmp_path,
        timeout=120,
        tools=["amass"],
        emit_json=True,
        run_id="run123",
        logger=_Logger(),
    )

    assert stats.status == "failure"
    assert stats.run_id == "run123"
    assert (tmp_path / "example.com" / "run123" / "stats.json").exists()
    assert (tmp_path / "example.com" / "latest" / "stats.json").exists()
    assert (tmp_path / "example.com" / "latest" / "subdomains.txt").exists()
    assert (tmp_path / "example.com" / "runs.jsonl").exists()
    assert (tmp_path / "example.com" / "dashboard.html").exists()
