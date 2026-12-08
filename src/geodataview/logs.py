"""
Logging setup. Call setup_logging once, in main.py.
Every module then logs with:  log = logging.getLogger(__name__)
"""

import logging
from pathlib import Path

def setup_logging(run_dir: Path | None = None, level: str = "INFO") -> None:
    """Log to the console, and to run_dir/run.log if run_dir is given."""
    handlers = [logging.StreamHandler()]
    if run_dir is not None:
        handlers.append(logging.FileHandler(Path(run_dir) / "run.log", encoding="utf-8"))
    logging.basicConfig(
        level=level,
        format="%(asctime)s  %(levelname)-7s %(name)s: %(message)s",
        datefmt="%H:%M:%S",
        handlers=handlers,
        force=True,
    )