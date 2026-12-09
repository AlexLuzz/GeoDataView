"""Campbell CR1000X hydro stations: read the files, name the columns, convert the raw signals."""

import logging
import re
import pandas as pd
from geodataview.hydro import calibration as cal

log = logging.getLogger(__name__)

def read_cr1000x(path):
    """Read a CR1000X TOA5 file, convert to numeric and index by time."""
    df = pd.read_csv(path, skiprows=[0, 2, 3], na_values=["NAN", -7999])
    df["TIMESTAMP"] = pd.to_datetime(df["TIMESTAMP"], errors="coerce")
    df = df.loc[df["TIMESTAMP"] >= "2020-01-01"]  # Remove invalid timestamps and logger clock resets.
    df = df.set_index("TIMESTAMP")
    df.index.name = "time"
    return df.apply(pd.to_numeric, errors="coerce")

class HydroData:
    """All the stations of a site, raw and converted.

    metadata: the site metadata file (YAML), e.g.
        logger:
          arrays:                                        # sensor type -> {logger column: variable}
            CS616: {Wat_Con_616: period}
            CS229: {SoilTemp: temperature, DelT: delta_t}
        stations:
          1A_PL_S2:                                      # found in the file names by station_pattern
            layers: {topsoil: 13, uncompacted_overburden: 48}   # material: bottom depth (cm), from the top
            CS616: [5, 18, 28]                           # depths (cm): Wat_Con_616(1), (2), (3)
            CS229: [5, 28]
            lysimeter: {depth_cm: 111, sensors: [CS229]} # numbered after the profile sensors: SoilTemp(3)

    raw: index "time", columns (station, type, depth_cm, location, variable), values as logged.
    Conversions return dataframes with multi index columns (station, type, depth_cm, location).
    Calibrations (JSON): {material: coefficients}, see calibration.py.
    """

    def __init__(self, metadata: dict):
        self.metadata = metadata
        self.raw = None

    def load_cr1000x(self, files: list, station_pattern: str) -> pd.DataFrame:
        """Read the files, name their columns and gather them in self.raw.

        station_pattern: regex finding the station in the file name, e.g. r"\\d[AB]_(?:SL|PL)_[PS]\\d?"
        for "CR1000X_MCM_1A_PL_S2.dat" (or simply "1A_PL_S2" to read the files of one station).
        """
        dfs = []
        for path in files:
            match = re.search(station_pattern, path.name)
            if match is None:
                raise ValueError(f"{path.name}: no station matching {station_pattern}")
            dfs.append(self.name_columns(match.group(), read_cr1000x(path)))

        # Stack every file. A timestamp found in several files (overlapping downloads, or several
        # stations) gives several rows: groupby merges them into one, keeping the last non-empty value.
        self.raw = pd.concat(dfs).groupby(level="time").last().sort_index(axis=1)
        return self.raw

    def name_columns(self, station: str, df: pd.DataFrame) -> pd.DataFrame:
        """Rename the columns names of one station to (station, type, depth_cm, location, layer, variable).

        From the metadata yaml file, build the logger name of every sensor column. 
        The columns are then picked by name, so their order in the
        file doesn't matter. Other columns (RECORD, Batt_Volt...) are dropped.
        The layer of a sensor is the first layer, from the top, whose bottom is below its depth.
        """
        station_metadata = self.metadata["stations"][station]
        lysimeter = station_metadata.get("lysimeter", {})
        layers = station_metadata["layers"]  # {layer: bottom depth (cm)}, from the top down

        names = {}  # e.g. "Wat_Con_616(3)": (station, "CS616", 28, "profile", "uncompacted_overburden", "period")
        for sensor_type, columns in self.metadata["logger"]["columns"].items():
            sensors = [(depth, "profile") for depth in station_metadata["profile"].get(sensor_type, [])]
            
            if sensor_type in lysimeter.get("sensors", []):
                sensors.append((lysimeter["depth_cm"], "lysimeter"))

            for number, (depth, location) in enumerate(sensors, start=1):
                # Retrieve the layer of this sensor: first layer below its depth
                layer = None
                for name, bottom_depth in layers.items():
                    if depth <= bottom_depth:
                        layer = name
                        break
                if layer is None:
                    raise ValueError(f"{station} {sensor_type} {depth} cm: below the last layer of the metadata")

                # Associate all logger variables with this physical sensor.
                for array, variable in columns.items():
                    if len(sensors) == 1:
                        column = array                   # single sensor: TM_raw
                    else:
                        column = f"{array}({number})"    # array: Wat_Con_616(3)
                    names[column] = (station, sensor_type, depth, location, layer, variable)

        # Keep only sensor columns present in the file.
        kept = [column for column in names if column in df]
        if len(kept) < len(names):
            log.warning("%s: %d of the %d sensor columns of the metadata are not in the file",
                        station, len(names) - len(kept), len(names))
        df = df[kept]
        # Name the columns with a multi index (station, type, depth_cm, location, layer, variable).
        df.columns = pd.MultiIndex.from_tuples(
            [names[column] for column in kept],
            names=["station", "sensor_type", "depth_cm", "location", "layer", "variable"])
        return df

    def retrieve_coefficients(self, calibration_dict: dict, column: tuple):
        """Calibration coefficients of one sensor (column: station, type, depth_cm, location, layer),
        or None with a warning if its layer is not in the calibration file {layer: coefficients}."""
        station, sensor_type, depth, _, layer = column
        if layer not in calibration_dict:
            log.warning("%s %s %s cm: no calibration for %s, sensor removed", station, sensor_type, depth, layer)
        return calibration_dict.get(layer)

    def select(self, variable: str) -> pd.DataFrame:
        """Raw columns of one variable ("period", "temperature", "delta_t", "permittivity"),
        columns (station, type, depth_cm, location)."""
        keep = self.raw.columns.get_level_values("variable") == variable
        return self.raw.loc[:, keep].droplevel("variable", axis=1)

    # The three conversions work the same way: start from the raw columns of the sensor (same column
    # names in the output), replace the values sensor by sensor, and remove a sensor that has no
    # calibration.

    def cs616_vwc(self, cs616_cal_dict: dict) -> pd.DataFrame:
        """VWC (m3/m3) from the CS616 period, corrected with the CS229 temperature at the same depth
        and location when there is one (not corrected otherwise)."""
        temperature = self.select("temperature")
        vwc = self.select("period")
        for column in list(vwc.columns):
            coefficients = self.retrieve_coefficients(cs616_cal_dict, column)
            if coefficients is None:
                vwc.pop(column)
                continue
            station, _, depth, location, layer = column
            soil_temperature = temperature.get((station, "CS229", depth, location, layer))  # None if no CS229
            vwc[column] = cal.cs616_vwc(vwc[column], coefficients, soil_temperature)
        return vwc

    def tm5_vwc(self, tm5_cal_dict: dict) -> pd.DataFrame:
        """VWC (m3/m3) from the 5TM permittivity."""
        vwc = self.select("permittivity")
        for column in list(vwc.columns):
            coefficients = self.retrieve_coefficients(tm5_cal_dict, column)
            if coefficients is None:
                vwc.pop(column)
                continue
            vwc[column] = cal.tm5_vwc(vwc[column], coefficients)
        return vwc

    def cs229_suction(self, cs229_cal_dict: dict) -> pd.DataFrame:
        """Matric suction (kPa) from the CS229 dT."""
        suction = self.select("delta_t")
        for column in list(suction.columns):
            coefficients = self.retrieve_coefficients(cs229_cal_dict, column)
            if coefficients is None:
                suction.pop(column)
                continue
            suction[column] = cal.cs229_suction(suction[column], coefficients)
        return suction