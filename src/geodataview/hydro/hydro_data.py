"""Campbell CR1000X hydro stations: read the files, name the columns from the site metadata, convert.

HydroLoader.raw: index "time", columns (station, type, depth_cm, location, quantity), values as logged.
Conversions return tables with columns (station, type, depth_cm, location).

Site metadata (YAML), the parts used here:
    logger:
      arrays:                                        # sensor type -> {logger column: quantity}
        CS616: {Wat_Con_616: period}
        CS229: {SoilTemp: temperature, DelT: delta_t}
    stations:
      1A_PL_S2:                                      # must appear in the file names
        layers: {topsoil: 13, uncompacted_overburden: 48}   # material: bottom depth (cm)
        CS616: [5, 18, 28]                           # depths (cm), in the logger array order
        CS229: [5, 28]
        lysimeter: {depth_cm: 111, sensors: [CS229]} # after the profile sensors in the arrays

Calibrations (JSON): {material or "default": coefficients}, see calibration.py.
"""

import logging

import pandas as pd

from geodataview.hydro import calibration as cal
from geodataview.loading_tools import resolve_files

log = logging.getLogger(__name__)

SENSOR = ["station", "type", "depth_cm", "location"]


def read_cr1000x(path) -> pd.DataFrame:
    """One CR1000X file (TOA5: 4 header lines, column names on the 2nd) -> float columns, "time" index."""
    df = pd.read_csv(path, skiprows=[0, 2, 3], na_values=["NAN", -7999], low_memory=False)
    df["TIMESTAMP"] = pd.to_datetime(df["TIMESTAMP"], errors="coerce")
    df = df[df["TIMESTAMP"] >= pd.Timestamp("2020-01-01")]  # drops bad timestamps and clock resets (1970)
    return df.set_index("TIMESTAMP").rename_axis("time").apply(pd.to_numeric, errors="coerce")


def column_names(station: dict, arrays: dict) -> dict[str, tuple]:
    """Logger column -> (type, depth_cm, location, quantity) for one station of the site metadata.

    The i-th sensor of a type is column i of its arrays: SoilTemp(i), DelT(i). Profile sensors come
    first, then the lysimeter one. A type with a single sensor has a bare column name (TM_raw).
    """
    names = {}
    lysimeter = station.get("lysimeter", {})
    for sensor_type, columns in arrays.items():
        sensors = [(depth, "profile") for depth in station.get(sensor_type, [])]
        if sensor_type in lysimeter.get("sensors", []):
            sensors.append((lysimeter["depth_cm"], "lysimeter"))

        for i, (depth, location) in enumerate(sensors, start=1):
            for column, quantity in columns.items():
                name = column if len(sensors) == 1 else f"{column}({i})"
                names[name] = (sensor_type, depth, location, quantity)
    return names


class HydroData:
    def __init__(self, site: dict):
        self.site = site
        self.raw = None

    def load_cr1000x(self, source, pattern: str = "*.dat") -> pd.DataFrame:
        """Read every file, find its station in the file name, merge the files of each station."""
        files = {}
        for path in resolve_files(source, pattern):
            station = next((name for name in self.site["stations"] if name in path.name), None)
            if station is None:
                log.warning("%s: no station of the site metadata in the file name, skipped", path.name)
                continue
            files.setdefault(station, []).append(read_cr1000x(path))

        stations = {}
        for station, parts in files.items():
            df = pd.concat(parts)
            df = df[~df.index.duplicated(keep="last")].sort_index()  # overlapping downloads

            names = column_names(self.site["stations"][station], self.site["logger"]["arrays"])
            missing = [column for column in names if column not in df]
            if missing:
                log.warning("%s: columns of the metadata not in the files: %s", station, missing)
            kept = [column for column in names if column in df]
            stations[station] = df[kept].set_axis(pd.MultiIndex.from_tuples([names[c] for c in kept]), axis=1)

        self.raw = pd.concat(stations, axis=1, names=SENSOR + ["quantity"]).sort_index(axis=1)
        return self.raw

    def select(self, quantity: str) -> pd.DataFrame:
        """Raw values of one quantity ("period", "temperature", "delta_t", "permittivity")."""
        return self.raw.xs(quantity, level="quantity", axis=1)

    def cs616_vwc(self, calibration: dict) -> pd.DataFrame:
        """VWC (m3/m3), period corrected with the CS229 temperature at the same depth and location."""
        temperature = self.select("temperature")
        vwc = {}
        for (station, sensor_type, depth, location), period, coefficients in self._sensors("CS616", "period", calibration):
            soil_temperature = temperature.get((station, "CS229", depth, location))  # None: not corrected
            vwc[(station, sensor_type, depth, location)] = cal.cs616_vwc(period, coefficients, soil_temperature)
        return self._table(vwc)

    def tm5_vwc(self, calibration: dict) -> pd.DataFrame:
        """VWC (m3/m3) from the 5TM permittivity."""
        return self._table({key: cal.tm5_vwc(values, coefficients)
                            for key, values, coefficients in self._sensors("5TM", "permittivity", calibration)})

    def cs229_suction(self, calibration: dict) -> pd.DataFrame:
        """Matric suction (kPa) from the CS229 dT."""
        return self._table({key: cal.cs229_suction(values, coefficients)
                            for key, values, coefficients in self._sensors("CS229", "delta_t", calibration)})

    def _sensors(self, sensor_type: str, quantity: str, calibration: dict):
        """Yield (sensor, values, coefficients) for every sensor of a type. The coefficients are those
        of the material of the layer containing the sensor, else "default"; no coefficients: skipped."""
        for (station, typ, depth, location, q), values in self.raw.items():
            if (typ, q) != (sensor_type, quantity):
                continue
            layers = self.site["stations"][station].get("layers", {})  # {material: bottom depth}, from the top
            material = next((m for m, bottom in layers.items() if depth <= bottom), None)
            coefficients = calibration.get(material, calibration.get("default"))
            if coefficients is None:
                log.warning("%s %s %s cm: no calibration for %s, skipped", station, sensor_type, depth, material)
                continue
            yield (station, sensor_type, depth, location), values, coefficients

    def _table(self, columns: dict) -> pd.DataFrame:
        """{sensor: Series} -> DataFrame with columns (station, type, depth_cm, location)."""
        if not columns:  # pandas can't name the levels of an empty column index
            return pd.DataFrame(index=self.raw.index)
        return pd.DataFrame(columns, index=self.raw.index).rename_axis(columns=SENSOR)