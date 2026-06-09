from __future__ import annotations

import argparse
from collections.abc import Sequence
from pathlib import Path
from uuid import uuid4

from .core import resolve_tools, run_enumeration
from .logging_config import configure_logging, with_run_id
from .validators import DomainValidationError
from .web import is_local_host, serve_directory


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="subscope",
        description="Passive subdomain enumeration wrapper for authorized security testing.",
    )
    parser.add_argument(
        "--domain",
        required=True,
        help="Target root domain (e.g., example.com)",
    )
    parser.add_argument(
        "--out",
        default="./output",
        help="Output directory (default: ./output)",
    )
    parser.add_argument(
        "--timeout",
        type=int,
        default=120,
        help="Timeout in seconds per tool (default: 120)",
    )
    parser.add_argument(
        "--tools",
        default=None,
        help="Comma-separated subset of tools: subfinder,assetfinder,amass",
    )
    parser.add_argument(
        "--debug",
        action="store_true",
        help="Enable debug logging and exception details",
    )
    parser.add_argument("--json", action="store_true", help="Also emit stats.json")
    parser.add_argument(
        "--workers",
        type=int,
        default=3,
        help="Concurrent tool workers (default: 3)",
    )
    parser.add_argument(
        "--serve-dashboard",
        action="store_true",
        help="Serve output directory over local HTTP",
    )
    parser.add_argument(
        "--host",
        default="127.0.0.1",
        help="Host for --serve-dashboard (default: 127.0.0.1)",
    )
    parser.add_argument(
        "--port",
        type=int,
        default=8000,
        help="Port for --serve-dashboard (default: 8000)",
    )
    parser.add_argument(
        "--allow-remote-dashboard",
        action="store_true",
        help="Allow --host to bind non-local interfaces (security-sensitive)",
    )
    return parser


def run(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    logger = configure_logging(debug=args.debug)
    run_id = uuid4().hex[:12]
    run_logger = with_run_id(logger, run_id)

    run_logger.info("status=starting")

    try:
        tools = resolve_tools(args.tools)
        stats = run_enumeration(
            domain=args.domain,
            out_dir=Path(args.out),
            timeout=args.timeout,
            tools=tools,
            emit_json=args.json,
            run_id=run_id,
            logger=run_logger,
            workers=args.workers,
        )

        if args.serve_dashboard:
            if not args.allow_remote_dashboard and not is_local_host(args.host):
                raise ValueError(
                    "refusing remote dashboard bind; use --allow-remote-dashboard "
                    "to acknowledge risk"
                )
            return serve_directory(
                Path(args.out),
                host=args.host,
                port=args.port,
                logger=run_logger,
            )
    except (DomainValidationError, ValueError, PermissionError) as exc:
        run_logger.error(str(exc))
        return 2
    except KeyboardInterrupt:
        run_logger.error("interrupted")
        return 130
    except OSError as exc:
        run_logger.error(f"os error: {exc}")
        return 2
    except Exception as exc:  # pragma: no cover - guardrail
        if args.debug:
            run_logger.exception("fatal_error")
        else:
            run_logger.error(f"fatal error: {exc}")
        return 1

    run_logger.info(
        "status=complete run_status=%s target=%s unique_results=%s duration_seconds=%.3f",
        stats.status,
        stats.target_domain,
        stats.unique_results,
        stats.duration_seconds,
    )
    return 0


def main() -> None:
    raise SystemExit(run())
