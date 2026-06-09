from __future__ import annotations

import logging
import sys


class KeyValueFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        run_id = getattr(record, "run_id", "-")
        base = f"level={record.levelname.lower()} run_id={run_id} msg={record.getMessage()}"
        if record.exc_info:
            return f"{base} exc_info=true"
        return base


def configure_logging(debug: bool = False) -> logging.Logger:
    logger = logging.getLogger("subscope")
    logger.setLevel(logging.DEBUG if debug else logging.INFO)
    logger.handlers.clear()

    handler = logging.StreamHandler(sys.stderr)
    handler.setLevel(logging.DEBUG if debug else logging.INFO)
    handler.setFormatter(KeyValueFormatter())
    logger.addHandler(handler)
    logger.propagate = False
    return logger


def with_run_id(
    logger: logging.Logger,
    run_id: str,
) -> logging.LoggerAdapter[logging.Logger]:
    return logging.LoggerAdapter(logger, {"run_id": run_id})
