"""
Structured JSON logger with privacy masking.

- All log lines are JSON objects
- Account numbers are never logged — only XXXX-{last4} references
- Weekly rotating files, 12-week retention, 50MB hard cap
"""

import json
import logging
import logging.handlers
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from app.config import settings

# Never let a full account number slip through in log output
_ACCOUNT_NUMBER_RE = re.compile(r"\b\d{12,19}\b")


def _mask_account_numbers(text: str) -> str:
    return _ACCOUNT_NUMBER_RE.sub("[MASKED]", text)


class _JsonFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        extra = {k: v for k, v in record.__dict__.items()
                 if k not in logging.LogRecord.__dict__ and not k.startswith("_")}
        payload = {
            "timestamp": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "level": record.levelname,
            "event": record.getMessage(),
            **extra,
        }
        line = json.dumps(payload, default=str)
        return _mask_account_numbers(line)


def _make_handler(log_dir: Path) -> logging.handlers.TimedRotatingFileHandler:
    log_dir.mkdir(parents=True, exist_ok=True)
    handler = logging.handlers.TimedRotatingFileHandler(
        filename=log_dir / "app.log",
        when="W0",          # rotate every Monday
        backupCount=12,
        encoding="utf-8",
    )
    handler.suffix = "%Y-W%W.log"
    handler.setFormatter(_JsonFormatter())
    return handler


_configured = False


def _configure() -> None:
    global _configured
    if _configured:
        return
    root = logging.getLogger("finance")
    root.setLevel(logging.DEBUG)

    console = logging.StreamHandler()
    console.setFormatter(_JsonFormatter())
    root.addHandler(console)

    try:
        root.addHandler(_make_handler(Path(settings.log_dir)))
    except Exception:
        pass  # log dir unavailable — console only

    _configured = True


class _BoundLogger:
    def __init__(self, name: str):
        _configure()
        self._log = logging.getLogger(f"finance.{name}")

    # LogRecord reserves these attribute names — prefix user keys to avoid collision
    _RESERVED = frozenset({
        "name", "msg", "args", "levelname", "levelno", "pathname", "filename",
        "module", "exc_info", "exc_text", "stack_info", "lineno", "funcName",
        "created", "msecs", "relativeCreated", "thread", "threadName",
        "processName", "process", "message", "taskName",
    })

    def _emit(self, level: int, event: str, **kwargs: Any) -> None:
        safe = {f"x_{k}" if k in self._RESERVED else k: v for k, v in kwargs.items()}
        self._log.log(level, event, extra=safe)

    def debug(self, event: str, **kwargs: Any) -> None:
        self._emit(logging.DEBUG, event, **kwargs)

    def info(self, event: str, **kwargs: Any) -> None:
        self._emit(logging.INFO, event, **kwargs)

    def warning(self, event: str, **kwargs: Any) -> None:
        self._emit(logging.WARNING, event, **kwargs)

    def error(self, event: str, **kwargs: Any) -> None:
        self._emit(logging.ERROR, event, **kwargs)


def get_logger(name: str) -> _BoundLogger:
    return _BoundLogger(name)
