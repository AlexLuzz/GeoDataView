"""Sensor calibrations: raw signal -> physical quantity. Series in, Series out."""

import pandas as pd
import numpy as np

def polynomial(x: pd.Series, coefficients: list | dict) -> pd.Series:
    """c0 + c1*x + c2*x**2 + ...

    coefficients: a list [c0, c1, ...] or a dict {"c0": ..., "c1": ...}. The dict is read by key
    name, so the order of the keys in the JSON file doesn't matter.
    """
    if isinstance(coefficients, dict):
        coefficients = [coefficients[f"c{i}"] for i in range(len(coefficients))]
    return sum(c * x**i for i, c in enumerate(coefficients))

def cs616_vwc(period_us: pd.Series, coefficients: dict, temperature_c: pd.Series | None = None,
              valid: tuple = (0.0, 0.7)) -> pd.Series:
    """Volumetric water content (m3/m3) from the CS616 period (microseconds).

    1. Temperature correction (Campbell CS616 manual): the period is brought back to 20 degC,
           period + (20 - T) * (0.526 - 0.052 * period + 0.00136 * period**2)
       Where the temperature is missing (no CS229 at this depth, or a gap), the period is left
       uncorrected: we keep an approximate VWC rather than losing it.

    2. Calibration. Two forms exist in our files, recognised by their number of coefficients:
       - 2 coefficients {c0, c1}: VWC = (c1 * period + c0)**2.
         Square of a line, not a polynomial: a negative bracket has no meaning and gives NaN.
       - 3 or more {c0, c1, c2, ...}: VWC = c0 + c1*period + c2*period**2 + ...
    Values outside `valid` become NaN.
    """
    period = period_us
    if temperature_c is not None:
        correction = (20 - temperature_c) * (0.526 - 0.052 * period + 0.00136 * period**2)
        period = period + correction.fillna(0)

    if len(coefficients) == 2:
        bracket = coefficients["c1"] * period + coefficients["c0"]
        vwc = bracket.where(bracket >= 0) ** 2
    else:
        vwc = polynomial(period, coefficients)
    return vwc.where(vwc.between(*valid))


def tm5_vwc(permittivity, coefficients, valid=(0.0, 0.7)) -> pd.Series:
    """Volumetric water content (m3/m3) from the 5TM permittivity, polynomial calibration.
    Values outside `valid` become NaN."""
    vwc = polynomial(permittivity, coefficients)
    return vwc.where(vwc.between(*valid))

def cs229_suction(delta_t: pd.Series, points: dict, dt_range=(0.6, 3)) -> pd.Series:
    """Matric suction (kPa) from the CS229 dT, by linear interpolation between the calibration
    points of the sensor, in log scale: log10(1 + suction) (the + 1 allows the 0 kPa point).

    points: {"delta_t": [...], "suction_kpa": [...]}, dT increasing.
    Below the first point: suction of the first point. Above the last one: NaN (drier than calibrated).
    """
    point_delta_t = np.array(points["delta_t"], dtype=float)
    point_log_suction = np.log10(1 + np.array(points["suction_kpa"], dtype=float))
    log_suction = np.interp(delta_t, point_delta_t, point_log_suction)
    suction = pd.Series(10 ** log_suction - 1, index=delta_t.index)
    return suction.where((delta_t >= dt_range[0]) & (delta_t <= dt_range[1]))