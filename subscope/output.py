from __future__ import annotations

import json
import shutil
from collections.abc import Iterable
from html import escape
from pathlib import Path
from uuid import uuid4

from .models import RunStats


def _as_int(value: object, default: int = 0) -> int:
    if isinstance(value, bool):
        return int(value)
    if isinstance(value, int):
        return value
    if isinstance(value, float):
        return int(value)
    if isinstance(value, str):
        try:
            return int(value)
        except ValueError:
            return default
    return default


def _as_float(value: object, default: float = 0.0) -> float:
    if isinstance(value, bool):
        return float(value)
    if isinstance(value, (int, float)):
        return float(value)
    if isinstance(value, str):
        try:
            return float(value)
        except ValueError:
            return default
    return default


def ensure_output_dir(path: Path) -> None:
    path.mkdir(parents=True, exist_ok=True)


def _atomic_write(path: Path, content: str) -> None:
    tmp_path = path.with_name(f".{path.name}.{uuid4().hex}.tmp")
    tmp_path.write_text(content, encoding="utf-8")
    tmp_path.replace(path)


def write_subdomains(path: Path, subdomains: Iterable[str]) -> None:
    content = "\n".join(subdomains)
    if content:
        content += "\n"
    _atomic_write(path, content)


def render_stats_markdown(stats: RunStats) -> str:
    selected = ", ".join(stats.tools_selected) if stats.tools_selected else "none"
    attempted = ", ".join(stats.tools_attempted) if stats.tools_attempted else "none"
    succeeded = ", ".join(stats.tools_succeeded) if stats.tools_succeeded else "none"
    skipped = (
        "\n".join(f"- {tool}: {reason}" for tool, reason in stats.tools_skipped.items())
        if stats.tools_skipped
        else "- none"
    )

    return (
        "# subscope stats\n\n"
        f"- run id: `{stats.run_id}`\n"
        f"- status: `{stats.status}`\n"
        f"- target domain: `{stats.target_domain}`\n"
        f"- timestamp (UTC): `{stats.timestamp_utc}`\n"
        f"- tools selected: {selected}\n"
        f"- tools attempted: {attempted}\n"
        f"- tools succeeded: {succeeded}\n"
        "- tools skipped/failed:\n"
        f"{skipped}\n"
        f"- total raw results: {stats.total_raw_results}\n"
        f"- unique results: {stats.unique_results}\n"
        f"- duration seconds: {stats.duration_seconds:.3f}\n"
    )


def write_stats_markdown(path: Path, stats: RunStats) -> None:
    _atomic_write(path, render_stats_markdown(stats))


def write_stats_json(path: Path, stats: RunStats) -> None:
    _atomic_write(path, json.dumps(stats.to_dict(), indent=2, sort_keys=True) + "\n")


def update_latest_snapshot(domain_dir: Path, run_dir: Path, emit_json: bool) -> None:
    latest_dir = domain_dir / "latest"
    ensure_output_dir(latest_dir)

    shutil.copy2(run_dir / "subdomains.txt", latest_dir / "subdomains.txt")
    shutil.copy2(run_dir / "stats.md", latest_dir / "stats.md")
    latest_json = latest_dir / "stats.json"
    if emit_json:
        shutil.copy2(run_dir / "stats.json", latest_json)
    elif latest_json.exists():
        latest_json.unlink()


def append_run_history(domain_dir: Path, stats: RunStats) -> None:
    history_path = domain_dir / "runs.jsonl"
    entry = {
        "run_id": stats.run_id,
        "timestamp_utc": stats.timestamp_utc,
        "status": stats.status,
        "duration_seconds": round(stats.duration_seconds, 3),
        "total_raw_results": stats.total_raw_results,
        "unique_results": stats.unique_results,
        "tools_selected": stats.tools_selected,
        "tools_succeeded": stats.tools_succeeded,
        "tools_skipped": stats.tools_skipped,
    }
    with history_path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(entry, sort_keys=True) + "\n")


def write_domain_dashboard(domain_dir: Path, domain: str) -> None:
    history_path = domain_dir / "runs.jsonl"
    if not history_path.exists():
        return

    events: list[dict[str, object]] = []
    for raw in history_path.read_text(encoding="utf-8").splitlines():
        if not raw.strip():
            continue
        try:
            parsed = json.loads(raw)
        except json.JSONDecodeError:
            continue
        if isinstance(parsed, dict):
            events.append(parsed)

    if not events:
        return

    events.sort(key=lambda item: str(item.get("timestamp_utc", "")), reverse=True)
    total_runs = len(events)
    success_runs = sum(1 for item in events if item.get("status") == "success")
    partial_runs = sum(1 for item in events if item.get("status") == "partial")
    failure_runs = sum(1 for item in events if item.get("status") == "failure")
    latest = events[0]

    rows = []
    for item in events[:200]:
        rows.append(
            "<tr>"
            f"<td>{escape(str(item.get('timestamp_utc', '-')))}</td>"
            f"<td>{escape(str(item.get('run_id', '-')))}</td>"
            f"<td>{escape(str(item.get('status', '-')))}</td>"
            f"<td>{escape(str(item.get('unique_results', '-')))}</td>"
            f"<td>{escape(str(item.get('duration_seconds', '-')))}</td>"
            "</tr>"
        )

    trend_events = list(reversed(events[:30]))
    chart_labels = [str(item.get("run_id", "-"))[:8] for item in trend_events]
    chart_unique = [_as_int(item.get("unique_results", 0), default=0) for item in trend_events]
    chart_duration = [
        _as_float(item.get("duration_seconds", 0), default=0.0) for item in trend_events
    ]

    html = f"""<!doctype html>
<html lang=\"en\">
<head>
  <meta charset=\"utf-8\" />
  <meta name=\"viewport\" content=\"width=device-width, initial-scale=1\" />
  <title>subscope dashboard - {escape(domain)}</title>
  <style>
    body {{ font-family: Inter, Arial, sans-serif; margin: 24px; background: #0b1220; color: #e6edf7; }}
    h1, h2 {{ margin: 0 0 12px 0; }}
    .grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(180px, 1fr)); gap: 12px; margin: 16px 0 24px; }}
    .card {{ background: #121a2b; border: 1px solid #22304d; border-radius: 10px; padding: 12px; }}
    .k {{ color: #9db0d0; font-size: 12px; }}
    .v {{ font-size: 24px; font-weight: 700; margin-top: 4px; }}
    .chart-grid {{ display: grid; grid-template-columns: 2fr 1fr; gap: 12px; margin-bottom: 24px; }}
    .chart-wrap {{ background: #121a2b; border: 1px solid #22304d; border-radius: 10px; padding: 12px; }}
    canvas {{ width: 100%; height: 220px; }}
    table {{ width: 100%; border-collapse: collapse; background: #121a2b; border: 1px solid #22304d; }}
    th, td {{ text-align: left; padding: 10px; border-bottom: 1px solid #22304d; font-size: 14px; }}
    th {{ color: #b9c8e3; }}
    .muted {{ color: #9db0d0; }}
    a {{ color: #8ec5ff; }}
  </style>
</head>
<body>
  <h1>subscope dashboard</h1>
  <div class=\"muted\">domain: <strong>{escape(domain)}</strong></div>

  <div class=\"grid\">
    <div class=\"card\"><div class=\"k\">Total runs</div><div class=\"v\">{total_runs}</div></div>
    <div class=\"card\"><div class=\"k\">Success</div><div class=\"v\">{success_runs}</div></div>
    <div class=\"card\"><div class=\"k\">Partial</div><div class=\"v\">{partial_runs}</div></div>
    <div class=\"card\"><div class=\"k\">Failure</div><div class=\"v\">{failure_runs}</div></div>
    <div class=\"card\"><div class=\"k\">Latest unique results</div><div class=\"v\">{escape(str(latest.get('unique_results', '-')))}</div></div>
  </div>

  <div class=\"chart-grid\">
    <div class=\"chart-wrap\">
      <h2>Unique results trend (last 30 runs)</h2>
      <canvas id=\"uniqueChart\"></canvas>
    </div>
    <div class=\"chart-wrap\">
      <h2>Status distribution</h2>
      <canvas id=\"statusChart\"></canvas>
    </div>
  </div>

  <div class=\"chart-wrap\" style=\"margin-bottom:24px;\">
    <h2>Duration trend (s, last 30 runs)</h2>
    <canvas id=\"durationChart\"></canvas>
  </div>

  <h2>Recent runs</h2>
  <table>
    <thead>
      <tr><th>Timestamp (UTC)</th><th>Run ID</th><th>Status</th><th>Unique Results</th><th>Duration (s)</th></tr>
    </thead>
    <tbody>
      {''.join(rows)}
    </tbody>
  </table>

  <p class=\"muted\">Data source: <code>{escape(str(history_path.name))}</code> · latest snapshot: <code>latest/</code></p>

  <script>
    const labels = {json.dumps(chart_labels)};
    const uniqueData = {json.dumps(chart_unique)};
    const durationData = {json.dumps(chart_duration)};
    const statusData = [
      {{ label: "success", value: {success_runs}, color: "#2ecc71" }},
      {{ label: "partial", value: {partial_runs}, color: "#f1c40f" }},
      {{ label: "failure", value: {failure_runs}, color: "#e74c3c" }}
    ];

    function drawLineChart(canvasId, values, color) {{
      const canvas = document.getElementById(canvasId);
      const ctx = canvas.getContext('2d');
      const w = canvas.width = canvas.offsetWidth * 2;
      const h = canvas.height = 220 * 2;
      const pad = 40;
      const maxV = Math.max(1, ...values);

      ctx.clearRect(0, 0, w, h);
      ctx.strokeStyle = '#2a3b60';
      ctx.lineWidth = 2;
      ctx.beginPath();
      ctx.moveTo(pad, h - pad);
      ctx.lineTo(w - pad, h - pad);
      ctx.moveTo(pad, pad);
      ctx.lineTo(pad, h - pad);
      ctx.stroke();

      if (!values.length) return;

      ctx.strokeStyle = color;
      ctx.lineWidth = 4;
      ctx.beginPath();
      values.forEach((v, i) => {{
        const x = pad + (i * (w - 2 * pad)) / Math.max(1, values.length - 1);
        const y = h - pad - ((v / maxV) * (h - 2 * pad));
        if (i === 0) ctx.moveTo(x, y); else ctx.lineTo(x, y);
      }});
      ctx.stroke();
    }}

    function drawPieChart(canvasId, slices) {{
      const canvas = document.getElementById(canvasId);
      const ctx = canvas.getContext('2d');
      const w = canvas.width = canvas.offsetWidth * 2;
      const h = canvas.height = 220 * 2;
      const cx = w / 2;
      const cy = h / 2;
      const r = Math.min(w, h) * 0.3;
      const total = slices.reduce((sum, s) => sum + s.value, 0) || 1;
      let start = -Math.PI / 2;

      ctx.clearRect(0, 0, w, h);

      slices.forEach((slice, idx) => {{
        const angle = (slice.value / total) * Math.PI * 2;
        ctx.beginPath();
        ctx.moveTo(cx, cy);
        ctx.arc(cx, cy, r, start, start + angle);
        ctx.closePath();
        ctx.fillStyle = slice.color;
        ctx.fill();

        ctx.fillStyle = '#e6edf7';
        ctx.font = '24px sans-serif';
        ctx.fillText(`${{slice.label}}: ${{slice.value}}`, 20, 40 + idx * 34);
        start += angle;
      }});
    }}

    drawLineChart('uniqueChart', uniqueData, '#8ec5ff');
    drawLineChart('durationChart', durationData, '#c792ea');
    drawPieChart('statusChart', statusData);
  </script>
</body>
</html>
"""
    _atomic_write(domain_dir / "dashboard.html", html)
