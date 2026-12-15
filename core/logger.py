"""Small rotating diagnostics that never record task titles."""

import logging
from logging.handlers import RotatingFileHandler
from pathlib import Path
from tempfile import gettempdir

from core.app_paths import get_app_data_dir
from core.version import APP_NAME

LOG_BYTES = 1024 * 1024
GENERATIONS = 3


def get_logger() -> logging.Logger:
    """Share one diagnostic stream across app services."""
    return logging.getLogger(APP_NAME.casefold())


def setup_logger() -> logging.Logger:
    """Prefer local settings, fall back to the temp directory, then silence."""
    log = get_logger()
    if log.handlers:
        return log
    log.setLevel(logging.INFO)
    log.propagate = False
    for directory in (get_app_data_dir, lambda: Path(gettempdir()) / APP_NAME):
        try:
            base = directory()
            base.mkdir(exist_ok=True, parents=True)
            out = RotatingFileHandler(
                base / "mreminder.log",
                maxBytes=LOG_BYTES,
                backupCount=GENERATIONS,
                encoding="utf-8",
            )
        except OSError:
            continue
        out.setFormatter(
            logging.Formatter("%(asctime)s [PID:%(process)d] %(levelname)s %(message)s")
        )
        log.addHandler(out)
        break
    else:
        log.addHandler(logging.NullHandler())
    return log
