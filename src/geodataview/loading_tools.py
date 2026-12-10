"""Helpers to load paths, parameter files and lists of data files."""

import json
from pathlib import Path
from types import SimpleNamespace

import yaml
import pandas as pd


def load_paths(json_file, user) -> SimpleNamespace:
    """paths.json -> paths.data_1a, ...; every value is relative to "user"."""
    config = load_json(json_file)
    return SimpleNamespace(user=user, **{key: user / value for key, value in config.items()})


def load_json(path):
    with Path(path).open("r", encoding="utf-8") as f:
        return json.load(f)

def load_weather(path):
    weather = load_csv(path, parse_dates=["date"], index_col="date").sort_index()
    weather = weather.replace(",", ".", regex=True).apply(pd.to_numeric, errors="coerce")  # decimal commas

    weather = pd.DataFrame({
        "Precipitation": weather["Precipitation"].resample("1D").sum(min_count=1),  # mm/day
        "Temperature": weather["Temperature"].resample("1D").mean(),               # degC
    })

    # Over 150 mm is a sensor error: NaN (unknown), not 0 (no rain). Cleaned before the daily total.
    weather["Precipitation"] = weather["Precipitation"].mask(weather["Precipitation"] > 150)

    return weather

def load_yaml(path):
    with Path(path).open("r", encoding="utf-8") as f:
        return yaml.safe_load(f)

def load_csv(path, **kwargs):
    """Read a CSV file into a pandas DataFrame, with the default encoding and separator."""
    import pandas as pd
    return pd.read_csv(path, encoding="utf-8", sep=";", **kwargs)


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