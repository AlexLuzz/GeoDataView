"""One hydro station.

data: raw values, DatetimeIndex "time", columns (type, depth_cm, location, quantity).
Conversion methods return new DataFrames with columns (depth_cm, location);
station.data is never changed.

Calibration dicts: {material or "default": coefficients}
    CS616: {"c0": ..., "c1": ...}     5TM and CS229: [c0, c1, c2, ...]
"""

import pandas as pd

from geodataview.hydro import calibration as cal


class HydroStation:
    def __init__(self, name: str, data: pd.DataFrame, materials: pd.Series):
        self.name = name
        self.data = data
        self.materials = materials  # indexed by (type, depth_cm, location)

    def get(self, sensor_type: str, quantity: str) -> pd.DataFrame:
        """Raw values of one sensor type and quantity; columns (depth_cm, location)."""
        try:
            return self.data.xs((sensor_type, quantity), level=("type", "quantity"), axis=1)
        except KeyError:
            return pd.DataFrame(index=self.data.index)

    def between(self, start: str | None = None, end: str | None = None) -> "HydroStation":
        """The same station restricted to a period (e.g. start="2021-01-01")."""
        return HydroStation(self.name, self.data.loc[start:end], self.materials)

    def cs616_to_vwc(self, calibration: dict, temperature_correction: bool = True) -> pd.DataFrame:
        """VWC (m3/m3); corrected with the CS229 temperature at the same depth, if any."""
        period = self.get("CS616", "period")
        temperature = self.get("CS229", "temperature") if temperature_correction else None
        out = {}
        for key in period.columns:
            c = self._coefficients(calibration, "CS616", key)
            t = temperature.get(key) if temperature is not None else None
            out[key] = cal.cs616_vwc(period[key], c["c0"], c["c1"], t)
        return self._frame(out)

    def tm5_to_vwc(self, calibration: dict) -> pd.DataFrame:
        permittivity = self.get("5TM", "permittivity")
        return self._frame({
            key: cal.tm5_vwc(permittivity[key], self._coefficients(calibration, "5TM", key))
            for key in permittivity.columns
        })

    def cs229_to_suction(self, calibration: dict) -> pd.DataFrame:
        delta_t = self.get("CS229", "delta_t")
        return self._frame({
            key: cal.cs229_suction(delta_t[key], self._coefficients(calibration, "CS229", key))
            for key in delta_t.columns
        })

    def _coefficients(self, calibration: dict, sensor_type: str, key: tuple):
        material = self.materials.get((sensor_type, *key))
        return calibration[material] if material in calibration else calibration["default"]

    def _frame(self, columns: dict) -> pd.DataFrame:
        if not columns:
            return pd.DataFrame(index=self.data.index)
        df = pd.DataFrame(columns, index=self.data.index)
        df.columns.names = ["depth_cm", "location"]
        return df