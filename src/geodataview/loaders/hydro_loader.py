"""Campbell CR1000X loggers: read TOA5 files and attach the site metadata. No value is changed.

Site metadata (dict, e.g. read from a JSON outside the repo):
    {station: {"sensors": [
        {"type": "CS616", "depth_cm": 7, "material": "topsoil",
         "location": "profile",                      # optional, default "profile"
         "columns": {"period": "Wat_Con_616(1)"}},
        ...]}}
The station of a file is the longest station name found in the file name.
"""

import logging
from pathlib import Path

import pandas as pd

from geodataview.hydro.station import HydroStation

log = logging.getLogger(__name__)
LEVELS = ["type", "depth_cm", "location", "quantity"]


def read_toa5(path: str | Path) -> pd.DataFrame:
    """One TOA5 file: 4 header lines, NaN codes "NAN" and -7999."""
    df = pd.read_csv(path, skiprows=[0, 2, 3], na_values=["NAN", -7999], low_memory=False)
    df["TIMESTAMP"] = pd.to_datetime(df["TIMESTAMP"], errors="coerce")
    df = df.dropna(subset=["TIMESTAMP"]).set_index("TIMESTAMP").rename_axis("time")
    return df.apply(pd.to_numeric, errors="coerce")


class HydroLoader:
    def __init__(self, site_metadata: dict):
        self.site = site_metadata

    def load_cr1000x(self, folder: str | Path, pattern: str = "*.dat") -> dict[str, HydroStation]:
        """Read and merge all files of a folder; one HydroStation per station found."""
        tables = {}
        for path in sorted(Path(folder).glob(pattern)):
            name = self._station_of(path)
            if name is None:
                log.warning("%s: no station of the metadata in the file name, skipped", path.name)
                continue
            tables.setdefault(name, []).append(read_toa5(path))

        stations = {}
        for name, parts in tables.items():
            raw = pd.concat(parts)
            raw = raw[~raw.index.duplicated(keep="last")].sort_index()
            stations[name] = self._to_station(name, raw)
        return stations

    def _station_of(self, path: Path) -> str | None:
        names = [name for name in self.site if name in path.stem]
        return max(names, key=len) if names else None

    def _to_station(self, name: str, raw: pd.DataFrame) -> HydroStation:
        columns, materials = {}, {}
        for sensor in self.site[name]["sensors"]:
            key = (sensor["type"], sensor["depth_cm"], sensor.get("location", "profile"))
            materials[key] = sensor.get("material")
            for quantity, column in sensor["columns"].items():
                if column not in raw:
                    log.warning("%s: column %s not in the files", name, column)
                    continue
                columns[column] = (*key, quantity)

        unmapped = [c for c in raw.columns if c not in columns]
        if unmapped:
            log.info("%s: columns not in the metadata (ignored): %s", name, unmapped)

        data = raw[list(columns)]
        data.columns = pd.MultiIndex.from_tuples(list(columns.values()), names=LEVELS)
        if data.columns.duplicated().any():
            raise ValueError(f"{name}: two columns describe the same sensor and quantity")
        log.info("%s: %d rows, %s to %s", name, len(data), data.index.min(), data.index.max())

        materials = pd.Series(materials, name="material").rename_axis(LEVELS[:3])
        return HydroStation(name, data, materials)