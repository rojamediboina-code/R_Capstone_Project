from __future__ import annotations

import contextvars
import logging
import time
from collections.abc import Generator
from contextlib import contextmanager

request_id_var: contextvars.ContextVar[str] = contextvars.ContextVar("request_id", default="")


class RequestIdFilter(logging.Filter):
    def filter(self, record: logging.LogRecord) -> bool:
        record.request_id = request_id_var.get() or "n/a"
        return True


def configure_logging(log_level: str) -> None:
    root = logging.getLogger()
    root.handlers.clear()
    root.setLevel(log_level.upper())

    handler = logging.StreamHandler()
    handler.setLevel(log_level.upper())
    handler.addFilter(RequestIdFilter())
    formatter = logging.Formatter(
        fmt="%(asctime)s %(levelname)s %(name)s request_id=%(request_id)s message=%(message)s"
    )
    handler.setFormatter(formatter)
    root.addHandler(handler)


@contextmanager
def timed_step(step_name: str) -> Generator[dict[str, float], None, None]:
    start = time.perf_counter()
    payload: dict[str, float] = {}
    try:
        yield payload
    finally:
        duration_ms = (time.perf_counter() - start) * 1000
        payload[step_name] = round(duration_ms, 2)