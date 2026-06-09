from __future__ import annotations

import ipaddress
import logging
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

LoggerLike = logging.Logger | logging.LoggerAdapter[logging.Logger]


LOCAL_HOSTS = {"localhost", "127.0.0.1", "::1"}


def is_local_host(host: str) -> bool:
    candidate = host.strip().lower()
    if candidate in LOCAL_HOSTS:
        return True
    try:
        return ipaddress.ip_address(candidate).is_loopback
    except ValueError:
        return False


def serve_directory(
    directory: Path,
    host: str,
    port: int,
    logger: LoggerLike,
) -> int:
    handler = partial(SimpleHTTPRequestHandler, directory=str(directory))
    httpd = ThreadingHTTPServer((host, port), handler)
    url = f"http://{host}:{port}"
    logger.info("status=serving url=%s root=%s", url, directory)

    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        logger.info("status=server_stopped")
        return 130
    finally:
        httpd.server_close()

    return 0
