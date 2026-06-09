from subscope.models import RunStats
from subscope.output import render_stats_markdown


def test_render_stats_markdown_contains_expected_sections() -> None:
    stats = RunStats(
        target_domain="example.com",
        tools_selected=["subfinder", "assetfinder", "amass"],
        tools_attempted=["subfinder", "assetfinder"],
        tools_succeeded=["subfinder"],
        tools_skipped={"assetfinder": "returncode_1", "amass": "not_installed"},
        total_raw_results=42,
        unique_results=20,
        duration_seconds=1.234,
        timestamp_utc="2026-06-08T00:00:00+00:00",
        run_id="abc123def456",
        status="partial",
    )

    markdown = render_stats_markdown(stats)

    assert "# subscope stats" in markdown
    assert "run id: `abc123def456`" in markdown
    assert "status: `partial`" in markdown
    assert "target domain: `example.com`" in markdown
    assert "tools selected: subfinder, assetfinder, amass" in markdown
    assert "tools attempted: subfinder, assetfinder" in markdown
    assert "- assetfinder: returncode_1" in markdown
    assert "- amass: not_installed" in markdown
    assert "total raw results: 42" in markdown
    assert "unique results: 20" in markdown
