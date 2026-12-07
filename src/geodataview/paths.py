"""
Project paths, read from a flat JSON file kept outside the repo.
Values may use ~ (home folder) and Windows variables such as %OneDrive - ETS%.
"""

import json
import os
from pathlib import Path
from types import SimpleNamespace


def load_paths(json_path: str | Path) -> SimpleNamespace:
    """Return the JSON entries as Paths: paths.cr1000x_1a, paths.output, ..."""
    entries = json.loads(Path(json_path).read_text(encoding="utf-8"))
    return SimpleNamespace(
        **{key: Path(os.path.expandvars(value)).expanduser() for key, value in entries.items()}
    )