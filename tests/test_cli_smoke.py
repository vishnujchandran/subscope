from pathlib import Path

from subscope import cli
from subscope.models import RunStats
from subscope.runners import run_tool


def test_cli_smoke_success(monkeypatch, tmp_path: Path) -> None:
    called: dict[str, object] = {}

    def fake_run_enumeration(domain, out_dir, timeout, tools, emit_json, run_id, logger, workers):
        called["domain"] = domain
        called["out_dir"] = out_dir
        called["timeout"] = timeout
        called["tools"] = tools
        called["emit_json"] = emit_json
        called["run_id"] = run_id
        called["workers"] = workers
        return RunStats(
            target_domain=domain,
            tools_selected=["subfinder"],
            tools_attempted=["subfinder"],
            tools_succeeded=["subfinder"],
            total_raw_results=1,
            unique_results=1,
            duration_seconds=0.01,
            timestamp_utc="2026-06-08T00:00:00+00:00",
            run_id=run_id,
            status="success",
        )

    monkeypatch.setattr(cli, "run_enumeration", fake_run_enumeration)

    code = cli.run(["--domain", "example.com", "--out", str(tmp_path), "--json"])

    assert code == 0
    assert called["domain"] == "example.com"
    assert called["emit_json"] is True
    assert isinstance(called["run_id"], str)
    assert len(called["run_id"]) == 12
    assert called["workers"] == 3


class _FakeCompleted:
    def __init__(self, returncode: int, stdout: str = "", stderr: str = "") -> None:
        self.returncode = returncode
        self.stdout = stdout
        self.stderr = stderr


def test_run_tool_with_mocked_subprocess(monkeypatch) -> None:
    class _Logger:
        def info(self, *args, **kwargs):
            return None

        def warning(self, *args, **kwargs):
            return None

    monkeypatch.setattr("subscope.runners.is_tool_installed", lambda tool: True)

    def fake_subprocess_run(command, stdout, stderr, timeout, check):
        assert command[0].endswith("subfinder")
        assert timeout == 120
        assert check is False
        stdout.write(b"a.example.com\nB.Example.com\n")
        stderr.write(b"")
        return _FakeCompleted(0)

    monkeypatch.setattr("subscope.runners.subprocess.run", fake_subprocess_run)

    result = run_tool("subfinder", "example.com", timeout=120, logger=_Logger())

    assert result.succeeded is True
    assert result.results == ["a.example.com", "B.Example.com"]


def test_cli_serve_dashboard_calls_server(monkeypatch, tmp_path: Path) -> None:
    called: dict[str, object] = {}

    def fake_run_enumeration(domain, out_dir, timeout, tools, emit_json, run_id, logger, workers):
        return RunStats(
            target_domain=domain,
            tools_selected=["subfinder"],
            tools_attempted=["subfinder"],
            tools_succeeded=["subfinder"],
            total_raw_results=1,
            unique_results=1,
            duration_seconds=0.01,
            timestamp_utc="2026-06-08T00:00:00+00:00",
            run_id=run_id,
            status="success",
        )

    def fake_serve_directory(directory, host, port, logger):
        called["directory"] = directory
        called["host"] = host
        called["port"] = port
        return 0

    monkeypatch.setattr(cli, "run_enumeration", fake_run_enumeration)
    monkeypatch.setattr(cli, "serve_directory", fake_serve_directory)

    code = cli.run(
        [
            "--domain",
            "example.com",
            "--out",
            str(tmp_path),
            "--serve-dashboard",
            "--host",
            "127.0.0.1",
            "--port",
            "9000",
        ]
    )

    assert code == 0
    assert called["directory"] == tmp_path
    assert called["host"] == "127.0.0.1"
    assert called["port"] == 9000


def test_cli_returns_130_on_interrupt(monkeypatch, tmp_path: Path) -> None:
    def fake_run_enumeration(*args, **kwargs):
        raise KeyboardInterrupt

    monkeypatch.setattr(cli, "run_enumeration", fake_run_enumeration)
    code = cli.run(["--domain", "example.com", "--out", str(tmp_path)])
    assert code == 130


def test_cli_rejects_remote_dashboard_without_explicit_flag(
    monkeypatch,
    tmp_path: Path,
) -> None:
    def fake_run_enumeration(domain, out_dir, timeout, tools, emit_json, run_id, logger, workers):
        return RunStats(
            target_domain=domain,
            tools_selected=["subfinder"],
            tools_attempted=["subfinder"],
            tools_succeeded=["subfinder"],
            total_raw_results=1,
            unique_results=1,
            duration_seconds=0.01,
            timestamp_utc="2026-06-08T00:00:00+00:00",
            run_id=run_id,
            status="success",
        )

    monkeypatch.setattr(cli, "run_enumeration", fake_run_enumeration)
    code = cli.run(
        [
            "--domain",
            "example.com",
            "--out",
            str(tmp_path),
            "--serve-dashboard",
            "--host",
            "0.0.0.0",
        ]
    )
    assert code == 2


def test_run_tool_failure_logs_stderr_snippet(monkeypatch) -> None:
    class _Logger:
        def __init__(self) -> None:
            self.messages: list[str] = []

        def info(self, *args, **kwargs):
            return None

        def warning(self, msg, *args):
            self.messages.append(msg % args)

    logger = _Logger()

    monkeypatch.setattr("subscope.runners.is_tool_installed", lambda tool: True)

    def fake_subprocess_run(command, stdout, stderr, timeout, check):
        stdout.write(b"")
        stderr.write(b"resolver failure: no network")
        return _FakeCompleted(1)

    monkeypatch.setattr("subscope.runners.subprocess.run", fake_subprocess_run)

    result = run_tool("amass", "example.com", timeout=120, logger=logger)

    assert result.succeeded is False
    assert any("stderr=resolver failure: no network" in message for message in logger.messages)
