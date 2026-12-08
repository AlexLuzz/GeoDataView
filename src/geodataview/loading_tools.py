"""Helpers to load paths, parameter files and lists of data files."""

import json
from pathlib import Path
from types import SimpleNamespace

import yaml


def load_paths(json_file) -> SimpleNamespace:
    """paths.json -> paths.data_1a, ...; every value is relative to "user"."""
    config = load_json(json_file)
    user = Path(config.pop("user"))
    return SimpleNamespace(user=user, **{key: user / value for key, value in config.items()})


def load_json(path):
    with Path(path).open("r", encoding="utf-8") as f:
        return json.load(f)


def load_yaml(path):
    with Path(path).open("r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def resolve_files(source: Path | str | list, pattern: str = "*") -> list[Path]:
    """A file, a folder (files matching pattern), a glob ("folder/*.dat") or a list -> sorted files."""
    if isinstance(source, list):
        return sorted(Path(f) for f in source if Path(f).is_file())

    source = Path(source)
    if source.is_file():
        return [source]
    if source.is_dir():
        return sorted(source.glob(pattern))
    if source.parent.is_dir():
        return sorted(source.parent.glob(source.name))
    raise FileNotFoundError(f"Path does not exist: {source}")